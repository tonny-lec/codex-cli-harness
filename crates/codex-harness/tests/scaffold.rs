#![cfg(unix)]

use std::fs;
use std::os::unix::fs::PermissionsExt;
use std::path::Path;
use std::process::{Command, Output};
use tempfile::TempDir;

fn scaffold(root: &Path, args: &[&str]) -> Output {
    Command::new("bash")
        .arg(
            Path::new(env!("CARGO_MANIFEST_DIR"))
                .join("../../codex/skills/project-init/scripts/scaffold.sh"),
        )
        .args(args)
        .env_remove("CODEX_HARNESS_TEMPLATE_DIR")
        .current_dir(root)
        .output()
        .unwrap()
}

#[test]
fn default_and_both_modes_signal_unconfigured_until_replaced() {
    let tmp = TempDir::new().unwrap();
    let root = tmp.path();
    assert!(scaffold(root, &["."]).status.success());
    let script = root.join(".codex/verify.sh");
    for arg in [None, Some("--fast"), Some("--full")] {
        let out = Command::new(&script).args(arg).output().unwrap();
        assert_eq!(out.status.code(), Some(78));
        assert!(String::from_utf8_lossy(&out.stderr).contains("CODEX_VERIFY_UNCONFIGURED"));
    }
    for args in [vec!["--bad"], vec!["--fast", "--full"]] {
        let out = Command::new(&script).args(args).output().unwrap();
        assert_eq!(out.status.code(), Some(2));
    }
}

#[test]
fn nested_guide_points_to_the_actual_script_and_reruns_preserve_user_files() {
    for (profile, script) in [
        ("legacy", "./verify.sh"),
        ("standard", "./.codex/verify.sh"),
    ] {
        let tmp = TempDir::new().unwrap();
        let root = tmp.path();
        assert!(Command::new("git")
            .current_dir(root)
            .args(["init", "-q", "-b", "feat/dev", "dev app"])
            .status()
            .unwrap()
            .success());
        let args = ["--nested", "--profile", profile, "outer", "dev app"];
        assert!(scaffold(root, &args).status.success());
        let outer = root.join("outer");
        let guide = outer.join("AGENTS.md");
        let instructions = fs::read_to_string(&guide).unwrap();
        for mode in ["--fast", "--full"] {
            assert!(instructions.contains(&format!("{script} {mode}")));
            let out = Command::new(script)
                .current_dir(&outer)
                .arg(mode)
                .output()
                .unwrap();
            assert_eq!(out.status.code(), Some(78));
        }
        assert_eq!(
            fs::read_to_string(outer.join(".codex-harness-profile")).unwrap(),
            format!("profile={profile}\nproject_rel=../dev app\n")
        );
        let verify = outer.join(script);
        fs::write(&guide, "project instructions").unwrap();
        fs::write(&verify, "test -f '../dev app/ok'\n").unwrap();
        fs::set_permissions(&verify, fs::Permissions::from_mode(0o640)).unwrap();
        assert!(scaffold(root, &args).status.success());
        assert_eq!(fs::read_to_string(guide).unwrap(), "project instructions");
        assert_eq!(
            fs::metadata(&verify).unwrap().permissions().mode() & 0o777,
            0o640
        );
        assert_eq!(fs::read_dir(root.join("dev app")).unwrap().count(), 1);
        let run = |mode: &str| {
            Command::new("bash")
                .current_dir(&outer)
                .arg(script)
                .arg(mode)
                .output()
                .unwrap()
                .status
                .code()
        };
        assert_eq!(run("--fast"), Some(1));
        assert_eq!(run("--full"), Some(1));
        fs::write(root.join("dev app/ok"), "ready").unwrap();
        assert_eq!(run("--fast"), Some(0));
        assert_eq!(run("--full"), Some(0));
    }
}

#[test]
fn git_managed_workspace_uses_only_the_selected_checkout() {
    let tmp = TempDir::new().unwrap();
    let root = tmp.path();
    let dev = root.join("製品 app");
    for dir in [".", "製品 app", "tools"] {
        assert!(Command::new("git")
            .current_dir(root)
            .args(["init", "-q", "-b", "feat/demo", dir])
            .status()
            .unwrap()
            .success());
    }
    fs::create_dir(root.join("docs")).unwrap();
    fs::write(root.join("docs/spec.md"), "private context").unwrap();
    fs::write(root.join("Cargo.toml"), "").unwrap();
    fs::write(dev.join("go.mod"), "module example.com/app\n").unwrap();
    assert_eq!(scaffold(root, &["--nested", "."]).status.code(), Some(2));
    let args = ["--nested", ".", "製品 app"];
    assert!(scaffold(root, &args).status.success());
    let suggest = || {
        Command::new(env!("CARGO_BIN_EXE_codex-harness"))
            .current_dir(root)
            .arg("suggest")
            .output()
            .unwrap()
    };
    let result = suggest();
    let out = String::from_utf8(result.stdout).unwrap();
    assert!(
        result.status.success() && out.contains("go test ./..."),
        "{out}"
    );
    assert!(!out.contains("cargo test") && !out.contains("private context"));
    let guide = fs::read_to_string(root.join("AGENTS.md")).unwrap();
    assert!(guide.contains(".codex-harness-profile") && guide.contains("docs/"));
    assert_eq!(
        fs::read_to_string(root.join("docs/spec.md")).unwrap(),
        "private context"
    );
    assert_eq!(fs::read_dir(&dev).unwrap().count(), 2);
    assert_eq!(fs::read_dir(root.join("tools")).unwrap().count(), 1);

    fs::write(root.join(".codex-harness-profile"), "project_rel=missing\n").unwrap();
    let result = suggest();
    assert!(!result.status.success());
    assert!(!String::from_utf8(result.stdout)
        .unwrap()
        .contains("cargo test"));
}

#[test]
fn conflicting_marker_stops_before_writing_other_files() {
    let tmp = TempDir::new().unwrap();
    let root = tmp.path();
    assert!(Command::new("git")
        .current_dir(root)
        .args(["init", "-q", "-b", "feat/dev", "dev"])
        .status()
        .unwrap()
        .success());
    let marker = root.join(".codex-harness-profile");
    let original = "profile=legacy\nproject_rel=dev\n";
    fs::write(&marker, original).unwrap();
    for args in [vec!["--nested", ".", "dev"], vec!["."]] {
        assert_eq!(scaffold(root, &args).status.code(), Some(2));
        assert_eq!(fs::read_to_string(&marker).unwrap(), original);
        assert_eq!(fs::read_dir(root).unwrap().count(), 2);
    }
}

#[test]
fn symlinked_config_directory_cannot_redirect_scaffolding_into_dev() {
    let tmp = TempDir::new().unwrap();
    let root = tmp.path();
    assert!(Command::new("git")
        .current_dir(root)
        .args(["init", "-q", "-b", "feat/dev", "dev"])
        .status()
        .unwrap()
        .success());
    std::os::unix::fs::symlink("dev", root.join(".codex")).unwrap();
    assert_eq!(
        scaffold(root, &["--nested", ".", "dev"]).status.code(),
        Some(2)
    );
    assert_eq!(fs::read_dir(root.join("dev")).unwrap().count(), 1);
    assert!(!root.join(".codex-harness-profile").exists());
    std::os::unix::fs::symlink("dev", root.join("harness-tests")).unwrap();
    assert_eq!(
        scaffold(root, &["--nested", "--profile", "legacy", ".", "dev"])
            .status
            .code(),
        Some(2)
    );
    assert!(!root.join(".codex-harness-profile").exists());
    assert!(!root.join("verify.sh").exists());
}

#[test]
fn nested_checkout_cannot_double_as_the_harness_directory() {
    for (profile, dev) in [("standard", ".codex"), ("legacy", "harness-tests")] {
        let tmp = TempDir::new().unwrap();
        let root = tmp.path();
        assert!(Command::new("git")
            .current_dir(root)
            .args(["init", "-q", "-b", "feat/dev", dev])
            .status()
            .unwrap()
            .success());
        let result = scaffold(root, &["--nested", "--profile", profile, ".", dev]);
        assert_eq!(result.status.code(), Some(2));
        assert_eq!(fs::read_dir(root.join(dev)).unwrap().count(), 1);
        assert!(!root.join(".codex-harness-profile").exists());
    }
}

#[test]
fn invalid_dev_git_or_ambiguous_arguments_do_not_create_a_contract() {
    let tmp = TempDir::new().unwrap();
    let root = tmp.path();
    fs::create_dir_all(root.join("dev/.git")).unwrap();
    for args in [
        vec!["--nested", ".", "dev"],
        vec![".", "dev"],
        vec!["--nested", ".", "dev", "extra"],
    ] {
        assert_eq!(scaffold(root, &args).status.code(), Some(2));
        assert_eq!(fs::read_dir(root).unwrap().count(), 1);
    }
}
