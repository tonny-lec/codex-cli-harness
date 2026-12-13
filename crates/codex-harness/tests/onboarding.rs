use std::fs;
use std::path::Path;
use std::process::{Command, Output};
use tempfile::TempDir;

fn run(home: &Path, project: &Path, args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_codex-harness"))
        .envs([
            ("HOME", home),
            ("CODEX_HOME", home.join(".codex").as_path()),
        ])
        .current_dir(project)
        .args(args)
        .output()
        .unwrap()
}

fn text(out: &Output) -> String {
    format!(
        "{}{}",
        String::from_utf8_lossy(&out.stdout),
        String::from_utf8_lossy(&out.stderr)
    )
}

#[test]
fn setup_preview_and_cancel_do_not_create_configuration() {
    let home = TempDir::new().unwrap();
    let project = TempDir::new().unwrap();
    let preview = run(home.path(), project.path(), &["setup", "--dry-run"]);
    assert!(preview.status.success(), "{}", text(&preview));
    assert!(text(&preview).contains("harness@codex-cli-harness"));
    let canceled = run(home.path(), project.path(), &["setup"]);
    assert!(!canceled.status.success());
    assert!(!home.path().join(".codex").exists());
}

#[test]
fn setup_refuses_conflicts_without_printing_config() {
    let home = TempDir::new().unwrap();
    let conf = home.path().join(".codex");
    fs::create_dir(&conf).unwrap();
    for value in [
        "model = 'private-sample'\n[marketplaces.codex-cli-harness]\nsource_type = 'local'\nsource = '/tmp/foreign'\n",
        "model = 'private-sample'\n[plugins.\"harness@codex-cli-harness\"]\nenabled = false\n",
        "model = 'private-sample'\n[broken",
    ] {
        fs::write(conf.join("config.toml"),value).unwrap();
        let output=run(home.path(),home.path(),&["setup","--yes"]);
        assert!(!output.status.success());
        assert!(!text(&output).contains("private-sample"));
        assert_eq!(fs::read_to_string(conf.join("config.toml")).unwrap(),value);
    }
    fs::write(conf.join("config.toml"), "# existing\n").unwrap();
    fs::write(conf.join("hooks.json"),r#"{"hooks":{"Stop":[{"hooks":[{"command":"$HOME/.local/bin/codex-harness hook stop"}]}]}}"#).unwrap();
    let legacy = run(home.path(), home.path(), &["setup", "--yes"]);
    assert!(!legacy.status.success());
    assert!(text(&legacy).contains("二重"));
    assert_eq!(
        fs::read_to_string(conf.join("config.toml")).unwrap(),
        "# existing\n"
    );
}

#[cfg(unix)]
#[test]
fn setup_rejects_linked_config_before_writing() {
    let home = TempDir::new().unwrap();
    let f = home.path().join("keep.toml");
    fs::write(&f, "# kept\n").unwrap();
    fs::create_dir(home.path().join(".codex")).unwrap();
    std::os::unix::fs::symlink(&f, home.path().join(".codex/config.toml")).unwrap();
    let r = run(home.path(), home.path(), &["setup", "--yes"]);
    assert!(!r.status.success());
    assert!(text(&r).contains("リンク"));
    assert_eq!(fs::read_to_string(f).unwrap(), "# kept\n");
}

#[test]
fn suggestions_read_manifests_without_running_or_disclosing_scripts() {
    let project = TempDir::new().unwrap();
    let home = TempDir::new().unwrap();
    let root = project.path();
    let unknown = run(home.path(), root, &["suggest"]);
    assert!(unknown.status.success(), "{}", text(&unknown));
    assert!(text(&unknown).contains("未設定"));
    fs::write(
        root.join("package.json"),
        r#"{"scripts":{"test":"echo private-sample > ran","lint":"lint","build":"make"}}"#,
    )
    .unwrap();
    fs::write(root.join("pnpm-lock.yaml"), "").unwrap();
    let r = run(home.path(), root, &["suggest"]);
    assert!(r.status.success());
    assert!(text(&r).contains("pnpm run test"));
    assert!(text(&r).contains("pnpm run lint"));
    assert!(!text(&r).contains("private-sample"));
    assert!(!root.join("ran").exists());
    assert!(!root.join(".codex").exists());
    fs::create_dir(root.join(".codex")).unwrap();
    let script = root.join(".codex/verify.sh");
    fs::write(
        &script,
        include_str!("../../../templates/project-codex/.codex/verify.sh"),
    )
    .unwrap();
    assert!(text(&run(home.path(), root, &["suggest"])).contains("ひな型"));
    fs::write(&script, "echo private-sample > ran\n").unwrap();
    let custom = run(home.path(), root, &["suggest"]);
    assert!(text(&custom).contains("既存"));
    assert!(!text(&custom).contains("private-sample"));
    assert!(!root.join("ran").exists());
}

#[test]
fn uninstall_without_plugin_is_a_noop() {
    let home = TempDir::new().unwrap();
    let r = run(home.path(), home.path(), &["uninstall", "--yes"]);
    assert!(r.status.success(), "{}", text(&r));
    assert!(!home.path().join(".codex").exists());
}
