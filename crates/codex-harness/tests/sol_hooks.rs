#![cfg(unix)]

use serde_json::{json, Value};
use std::fs;
use std::io::Write;
use std::os::unix::fs::{MetadataExt, PermissionsExt};
use std::path::Path;
use std::process::{Command, Stdio};

#[test]
fn bridge_rejects_bad_protocol_without_a_sol_installation() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let result = Command::new("python3")
        .args(["-I", "-B", "tests/sol_protocol.py"])
        .current_dir(root)
        .envs([("CODEX_HARNESS_BIN", env!("CARGO_BIN_EXE_codex-harness"))])
        .output()
        .unwrap();
    assert!(result.status.success(), "{result:?}");
}

fn invoke(
    home: &Path,
    cwd: &Path,
    event: &str,
    fixture: &str,
    role: Option<(&str, &str)>,
) -> String {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let raw = fs::read_to_string(root.join(format!("tests/fixtures/{fixture}.json"))).unwrap();
    let mut request: Value = serde_json::from_str(&raw).unwrap();
    request["cwd"] = json!(cwd);
    request["session_id"] = json!(if role.is_some() { "child" } else { "parent" });
    request["source"] = json!("compact");
    let mut child = Command::new(env!("CARGO_BIN_EXE_codex-harness"))
        .args(["hook", event])
        .current_dir(cwd)
        .env_remove("SOL_ROLE")
        .env_remove("SOL_BRIDGE_DIR")
        .env_remove("SOL_DEPTH")
        .env_remove("SOL_PARENT_RUN_ID")
        .envs([
            ("CODEX_HOME", home.display().to_string()),
            (
                "PATH",
                format!("{}:{}", home.display(), std::env::var("PATH").unwrap()),
            ),
        ])
        .envs(role)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(request.to_string().as_bytes())
        .unwrap();
    let result = child.wait_with_output().unwrap();
    let denied = matches!(
        fixture,
        "user_prompt_secret" | "pre_tool_bash_env" | "pre_tool_git_add_all"
    );
    assert_eq!(
        result.status.code(),
        Some(if denied { 2 } else { 0 }),
        "{event}: {result:?}"
    );
    String::from_utf8(result.stdout).unwrap()
}

#[test]
fn session_start_uses_only_the_selected_private_bridge_directory() {
    let tmp = tempfile::tempdir().unwrap();
    let root = tmp.path().canonicalize().unwrap();
    let cwd = root.join("project");
    let home = root.join("config");
    let dir = root.join("private 日本語");
    for d in [&cwd, &home, &dir] {
        fs::create_dir(d).unwrap();
        fs::set_permissions(d, fs::Permissions::from_mode(0o700)).unwrap();
    }
    fs::write(
        home.join("harness-policy.toml"),
        include_str!("../../../codex/harness-policy.toml"),
    )
    .unwrap();
    fs::create_dir(home.join(".git")).unwrap();
    let meta = cwd.metadata().unwrap();
    let marker = dir.join(format!("{}-{}.json", meta.dev(), meta.ino()));
    let contents = json!({"version":1,"root":cwd,"codex_home":home,"untrusted":"MUST_NOT_APPEAR"});
    fs::write(&marker, contents.to_string()).unwrap();
    fs::set_permissions(&marker, fs::Permissions::from_mode(0o600)).unwrap();
    let start = |selected: &str| {
        invoke(
            &home,
            &cwd,
            "session-start",
            "session_start",
            Some(("SOL_BRIDGE_DIR", selected)),
        )
    };
    let selected = dir.to_str().unwrap();
    assert!(start(selected).is_empty());
    assert!(start("relative").is_empty());
    fs::write(dir.join(".git"), "").unwrap();
    assert!(start(selected).is_empty());
    fs::remove_file(dir.join(".git")).unwrap();
    fs::set_permissions(&marker, fs::Permissions::from_mode(0o644)).unwrap();
    assert!(start(selected).is_empty());
    fs::set_permissions(&marker, fs::Permissions::from_mode(0o600)).unwrap();
    fs::write(
        &marker,
        json!({"version":1,"root":cwd,"codex_home":root}).to_string(),
    )
    .unwrap();
    assert!(start(selected).is_empty());

    // Registration still identifies the parent for telemetry, never for routing.
    let log = fs::read_dir(home.join("telemetry"))
        .unwrap()
        .next()
        .unwrap()
        .unwrap()
        .path();
    let events = fs::read_to_string(log).unwrap();
    let roles: Vec<_> = events
        .lines()
        .map(|line| serde_json::from_str::<Value>(line).unwrap()["role"].clone())
        .collect();
    assert_eq!(
        roles,
        [
            "sol_parent",
            "standalone",
            "standalone",
            "standalone",
            "standalone"
        ]
    );
}

#[test]
fn registration_does_not_route_conversations_or_change_protections() {
    let project = tempfile::tempdir().unwrap();
    let home = tempfile::tempdir().unwrap();
    let (cwd, home) = (project.path(), home.path());
    fs::write(
        home.join("harness-policy.toml"),
        include_str!("../../../codex/harness-policy.toml"),
    )
    .unwrap();
    for name in ["terminal-notifier", "notify-send"] {
        fs::write(home.join(name), "#!/bin/sh\nexit 0\n").unwrap();
        fs::set_permissions(home.join(name), fs::Permissions::from_mode(0o700)).unwrap();
    }
    let start = |role| invoke(home, cwd, "session-start", "session_start", role);
    assert!(start(None).is_empty());
    let meta = cwd.metadata().unwrap();
    fs::create_dir(home.join("sol-bridge")).unwrap();
    let optin = home.join(format!("sol-bridge/{}-{}.json", meta.dev(), meta.ino()));
    fs::set_permissions(home.join("sol-bridge"), fs::Permissions::from_mode(0o700)).unwrap();
    fs::write(&optin, r#"{"version":1,"untrusted":"MUST_NOT_APPEAR"}"#).unwrap();
    fs::set_permissions(&optin, fs::Permissions::from_mode(0o600)).unwrap();
    assert!(start(None).is_empty());
    let prompt = || invoke(home, cwd, "user-prompt-submit", "user_prompt_safe", None);
    assert!(prompt().is_empty());
    let followup = prompt();
    assert!(followup.contains("UserPromptSubmit"));
    assert!(!followup.contains("MUST_NOT_APPEAR"));
    assert!(!followup
        .split(|c: char| !c.is_alphanumeric())
        .any(|word| word.eq_ignore_ascii_case("sol")));
    for pair in [
        ("SOL_ROLE", "worker"),
        ("SOL_DEPTH", "1"),
        ("SOL_PARENT_RUN_ID", "op-test"),
    ] {
        assert!(start(Some(pair)).is_empty());
    }
    for role in [None, Some(("SOL_ROLE", "worker"))] {
        for (hook, fixture) in [
            ("user-prompt-submit", "user_prompt_secret"),
            ("pre-tool-use", "pre_tool_bash_env"),
            ("pre-tool-use", "pre_tool_git_add_all"),
            ("pre-tool-use", "pre_tool_safe_command"),
            ("permission-request", "permission_request"),
            ("post-tool-use", "post_tool_clean"),
            ("stop", "stop"),
            ("session-end", "session_end"),
        ] {
            invoke(home, cwd, hook, fixture, role);
        }
    }
    fs::write(cwd.join(".sol-worker"), "").unwrap();
    assert!(start(None).is_empty());
    let file = fs::read_dir(home.join("telemetry"))
        .unwrap()
        .next()
        .unwrap()
        .unwrap()
        .path();
    let events = fs::read_to_string(file).unwrap();
    for role in ["child", "parent"] {
        let rows = events
            .lines()
            .map(|s| serde_json::from_str::<Value>(s).unwrap())
            .filter(|e| e["session_id"] == role)
            .collect::<Vec<_>>();
        let expected = if role == "parent" {
            "sol_parent"
        } else {
            "sol_worker"
        };
        for e in rows.iter().filter(|e| e["event"] != "SessionStart") {
            assert_eq!(e["role"], expected, "{e:?}");
        }
        assert!(rows
            .iter()
            .any(|e| e["event"] == "Stop" && e["verification"]["outcome"] == "not_applicable"));
        assert!(rows.iter().any(|e| e["reason_code"] == "SECRET_DETECTED"));
        assert!(rows.iter().any(|e| e["reason_code"] == "GIT_ADD_ALL"));
    }
    assert!(events
        .lines()
        .map(|s| serde_json::from_str::<Value>(s).unwrap())
        .any(|e| e["role"] == "sol_worker"
            && e["session_id"] == "parent"
            && e["event"] == "SessionStart"));
}

#[test]
fn summary_distinguishes_missing_logs_duplicates_roles_and_time_windows() {
    let dir = tempfile::tempdir().unwrap();
    let home = dir.path();
    let command = |days| {
        Command::new(env!("CARGO_BIN_EXE_codex-harness"))
            .arg("--codex-home")
            .arg(home)
            .args(["telemetry", "summary", "--days", days, "--json"])
            .output()
            .unwrap()
    };
    let report = || {
        let output = command("7");
        assert!(output.status.success(), "{output:?}");
        serde_json::from_slice::<Value>(&output.stdout).unwrap()
    };
    let missing = report();
    assert_eq!(missing["coverage"]["state"], "unavailable");
    assert_eq!(missing["total_events"], 0);
    let telemetry = home.join("telemetry");
    fs::create_dir(&telemetry).unwrap();
    let now = chrono::Utc::now();
    let event = json!({
        "ts": now.to_rfc3339(), "session_id": "fixture-private", "repo": "internal-fixture",
        "branch":"abc", "is_worktree":false, "event":"Stop", "duration_ms":5,
        "decision":"allow", "reason_code":"CLEAN_TREE"
    });
    let mut rows = vec![event.clone(), event.clone()];
    for (role, ms) in [("sol_worker", 1), ("sol_parent", 12)] {
        let mut e = event.clone();
        e["role"] = json!(role);
        e["duration_ms"] = json!(ms);
        rows.push(e);
    }
    for ts in [
        "invalid".into(),
        (now + chrono::Duration::days(1)).to_rfc3339(),
        (now - chrono::Duration::days(10)).to_rfc3339(),
    ] {
        let mut e = event.clone();
        e["ts"] = json!(ts);
        rows.push(e);
    }
    let mut text = rows
        .iter()
        .map(Value::to_string)
        .collect::<Vec<_>>()
        .join("\n");
    text.push_str("\n{broken\n");
    fs::write(telemetry.join("events-sample.jsonl"), text).unwrap();
    let stats = report();
    assert_eq!(stats["coverage"]["state"], "partial");
    assert_eq!(stats["coverage"]["duplicates"], 1);
    assert_eq!(stats["coverage"]["invalid"], 2);
    assert_eq!(stats["coverage"]["future"], 1);
    assert_eq!(stats["coverage"]["older"], 1);
    assert_eq!(stats["total_events"], 3);
    assert_eq!(
        stats["by_role"],
        json!({"unknown":1,"sol_parent":1,"sol_worker":1})
    );
    assert_eq!(stats["verification_outcomes"]["not_run"], 3);
    assert_eq!(stats["duration_ms"]["Stop"]["p50"], 5);
    assert_eq!(stats["duration_ms"]["Stop"]["p90"], 12);
    assert!(!stats.to_string().contains("fixture-private"));
    assert!(!stats.to_string().contains("internal-fixture"));
    fs::write(
        telemetry.join("events-sample.jsonl"),
        rows.last().unwrap().to_string(),
    )
    .unwrap();
    let old = report();
    assert_eq!(old["coverage"]["state"], "unavailable");
    assert_eq!(old["coverage"]["older"], 1);
    assert_eq!(command("4294967295").status.code(), Some(1));
}

#[test]
fn opting_out_of_recording_keeps_the_policy() {
    let home = tempfile::tempdir().unwrap();
    fs::write(
        home.path().join("harness-policy.toml"),
        include_str!("../../../codex/harness-policy.toml"),
    )
    .unwrap();
    let project = tempfile::tempdir().unwrap();
    invoke(
        home.path(),
        project.path(),
        "pre-tool-use",
        "pre_tool_git_add_all",
        Some(("CODEX_HARNESS_NO_TELEMETRY", "1")),
    );
    assert!(!home.path().join("telemetry").exists());
}
