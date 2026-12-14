#![cfg(unix)]
use serde_json::{json, Value};
use std::fs;
use std::io::Write;
use std::os::unix::fs::{symlink, PermissionsExt};
use std::path::Path;
use std::process::{Command, Stdio};

fn policy(home: &Path) {
    fs::write(
        home.join("harness-policy.toml"),
        include_str!("../../../codex/harness-policy.toml"),
    )
    .unwrap();
}

fn git(repo: &Path, args: &[&str]) {
    assert!(Command::new("git")
        .current_dir(repo)
        .args(args)
        .status()
        .unwrap()
        .success());
}

fn guarded(home: &Path, repo: &Path, path: &str, command: &str, hook: bool) -> i32 {
    let (args, body) = if hook {
        (
            vec!["hook", "pre-tool-use"],
            json!({"cwd":repo, "tool_name":"Bash", "tool_input":{"command":command}}),
        )
    } else {
        (
            vec!["sol-guard"],
            json!({"paths":[], "text":"", "checks":[command.split_whitespace().collect::<Vec<_>>()]}),
        )
    };
    let mut child = Command::new(env!("CARGO_BIN_EXE_codex-harness"))
        .args(args)
        .current_dir(repo)
        .envs([("CODEX_HOME", home.as_os_str()), ("PATH", path.as_ref())])
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(body.to_string().as_bytes())
        .unwrap();
    child.wait().unwrap().code().unwrap()
}

#[test]
fn require_a_confirmed_local_branch_for_both_entry_points() {
    let temp = tempfile::tempdir().unwrap();
    let home = temp.path();
    policy(home);
    let repo = home.join("project");
    fs::create_dir(&repo).unwrap();
    git(&repo, &["init", "-q", "-b", "fix/demo"]);
    let path = std::env::var("PATH").unwrap();
    for hook in [true, false] {
        let guard = |path: &str, command| guarded(home, &repo, path, command, hook);
        assert_eq!(guard(&path, "git commit -m example"), 0);
        assert_eq!(guard("", "git status"), 0);
        assert_eq!(guard("", "git commit -m example"), 2);
        assert_eq!(guard(&path, "git --git-dir=elsewhere commit"), 2);
        assert_eq!(guard(&path, "env GIT_DIR=elsewhere git commit"), 2);
        assert_eq!(guard(&path, "git -C missing commit"), 2);
    }
    git(
        &repo,
        &[
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=example@example.com",
            "commit",
            "--allow-empty",
            "-qm",
            "start",
        ],
    );
    git(&repo, &["branch", "-m", "main"]);
    git(&repo, &["tag", "main"]);
    for hook in [true, false] {
        assert_eq!(guarded(home, &repo, &path, "git commit", hook), 2);
    }
    git(&repo, &["checkout", "--detach", "-q"]);
    assert_eq!(guarded(home, &repo, &path, "git commit", true), 2);
}

#[test]
fn ignore_a_checkout_local_git_and_stop_on_relative_user_home() {
    let temp = tempfile::tempdir().unwrap();
    let repo = temp.path().join("project");
    fs::create_dir(&repo).unwrap();
    policy(temp.path());
    fs::write(repo.join("git"), "#!/bin/sh\n: > invoked\n").unwrap();
    fs::set_permissions(repo.join("git"), fs::Permissions::from_mode(0o700)).unwrap();
    assert_eq!(
        guarded(
            temp.path(),
            &repo,
            repo.to_str().unwrap(),
            "git commit",
            true
        ),
        2
    );
    assert!(!repo.join("invoked").exists());
    // The CLI rejects an invalid home before reading the hook's stdin.
    let rejected = Command::new(env!("CARGO_BIN_EXE_codex-harness"))
        .args(["hook", "pre-tool-use"])
        .current_dir(&repo)
        .envs([("CODEX_HOME", "local"), ("PATH", "")])
        .output()
        .unwrap();
    assert_eq!(rejected.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&rejected.stderr).contains("absolute CODEX_HOME or HOME"));
    assert!(!repo.join("local").exists());
}

#[test]
fn runtime_writes_keep_user_permissions_and_reject_linked_destinations() {
    use codex_harness::hooks::SessionState;
    let temp = tempfile::tempdir().unwrap();
    let home = temp.path();
    let state = SessionState {
        session_id: "runtime".into(),
        ..Default::default()
    };
    state.save(home).unwrap();
    assert!(SessionState::load(home, "runtime").is_some());
    let path = SessionState::state_path(home, "runtime");
    let original = home.join("preserve");
    fs::rename(&path, &original).unwrap();
    fs::write(&original, "preserve").unwrap();
    symlink(&original, &path).unwrap();
    assert!(state.save(home).is_err());
    assert_eq!(fs::read_to_string(&original).unwrap(), "preserve");
    let outside = home.join("elsewhere");
    fs::create_dir(&outside).unwrap();
    symlink(&outside, home.join("telemetry")).unwrap();
    policy(home);
    assert_eq!(guarded(home, home, "", "git status", true), 0);
    assert_eq!(fs::read_dir(outside).unwrap().count(), 0);
    fs::set_permissions(home.join("state"), fs::Permissions::from_mode(0o500)).unwrap();
    assert!(SessionState::default().save(home).is_err());
    assert_eq!(
        home.join("state").metadata().unwrap().permissions().mode() & 0o777,
        0o500
    );
    fs::set_permissions(home.join("state"), fs::Permissions::from_mode(0o700)).unwrap();
}

#[test]
fn strict_validation_requires_a_successful_codex_config_check() {
    let temp = tempfile::tempdir().unwrap();
    let binary = temp.path().join("codex");
    let check = |reply: &str, status: u8| {
        fs::write(
            &binary,
            format!("#!/bin/sh\necho '{reply}'\nexit {status}\n"),
        )
        .unwrap();
        fs::set_permissions(&binary, fs::Permissions::from_mode(0o700)).unwrap();
        let out = Command::new(env!("CARGO_BIN_EXE_codex-harness"))
            .args(["validate", "--strict"])
            .envs([("CODEX_HOME", temp.path()), ("PATH", temp.path())])
            .output()
            .unwrap();
        String::from_utf8(out.stdout)
            .unwrap()
            .contains("[PASS] codex-cli-schema:")
    };
    let ok = r#"{"checks":{"config.load":{"status":"ok","details":{"config.toml parse":"ok"}}}}"#;
    assert!(check(ok, 0));
    assert!(!check("{}", 0));
    assert!(!check(ok, 1));
    assert!(!check(
        &ok.replace("\"status\":\"ok\"", "\"status\":\"fail\""),
        0
    ));
    let offline = r#"{"overallStatus":"fail","checks":{"config.load":{"status":"ok","details":{"config.toml parse":"ok"}},"auth.credentials":{"status":"fail"}}}"#;
    assert!(check(offline, 1));
}

#[test]
fn doctor_uses_installed_hooks_and_checks_real_policy_and_private_storage() {
    let temp = tempfile::tempdir().unwrap();
    let home = temp.path().join("日本語 home");
    let config = home.join(".codex");
    let bin = home.join("custom bin");
    fs::create_dir_all(&config).unwrap();
    fs::create_dir_all(&bin).unwrap();
    let harness = bin.join("codex-harness");
    symlink(env!("CARGO_BIN_EXE_codex-harness"), &harness).unwrap();
    for name in ["state", "telemetry"] {
        let dir = config.join(name);
        fs::create_dir(&dir).unwrap();
        fs::set_permissions(dir, fs::Permissions::from_mode(0o700)).unwrap();
    }
    let hooks = include_str!("../../../codex/hooks.json")
        .replace("$HOME/.local/bin/codex-harness", harness.to_str().unwrap());
    fs::write(config.join("hooks.json"), &hooks).unwrap();
    fs::write(config.join("config.toml"), "").unwrap();
    policy(&config);
    for name in ["codex", "git"] {
        fs::write(bin.join(name), "#!/bin/sh\necho version\n").unwrap();
        fs::set_permissions(bin.join(name), fs::Permissions::from_mode(0o700)).unwrap();
    }
    let report = || {
        let res = Command::new(&harness)
            .args(["doctor", "--json"])
            .envs([("CODEX_HOME", &config), ("HOME", &home), ("PATH", &bin)])
            .output()
            .unwrap();
        serde_json::from_slice::<Value>(&res.stdout).unwrap()
    };
    let good = report();
    assert_eq!(good["ok"], true, "{good}");
    fs::write(
        config.join("hooks.json"),
        hooks.replace("hook pre-tool-use", "hook stop"),
    )
    .unwrap();
    assert_eq!(report()["ok"], false);
    fs::write(config.join("hooks.json"), hooks).unwrap();
    fs::write(config.join("harness-policy.toml"), "invalid = [").unwrap();
    assert_eq!(report()["ok"], false);
    policy(&config);
    fs::set_permissions(config.join("state"), fs::Permissions::from_mode(0o500)).unwrap();
    assert_eq!(report()["ok"], false);
}
