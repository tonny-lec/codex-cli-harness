use std::io::Read;
use std::path::Path;
use std::process::{Command, Stdio};
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

use super::{MARKET, PLUGIN, SOURCE};

/// Use Codex's own configuration editor. Do not forward config or Git diagnostics.
pub(super) fn plugin(home: &Path, args: &[&str]) -> Result<Vec<u8>, &'static str> {
    // Resolve relative overrides before changing the child's working directory.
    let absolute = std::path::absolute(home).map_err(|_| "設定先を特定できません。")?;
    let mut cmd = Command::new("codex");
    cmd.arg("plugin")
        .args(args)
        .envs([("CODEX_HOME", absolute)])
        .envs([("GIT_TERMINAL_PROMPT", "0")])
        .current_dir(dirs::home_dir().ok_or("ホームを特定できません。")?)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    #[cfg(unix)]
    std::os::unix::process::CommandExt::process_group(&mut cmd, 0);
    let mut child = cmd
        .spawn()
        .map_err(|_| "Codex CLI を起動できません。codex --version を確認してください。")?;
    let pipe = child.stdout.take().expect("stdout was piped");
    let (tx, rx) = mpsc::channel();
    thread::spawn(move || {
        let mut bytes = Vec::new();
        let result = pipe
            .take(1024 * 1024)
            .read_to_end(&mut bytes)
            .map(|_| bytes);
        let _ = tx.send(result);
    });
    let end = Instant::now() + Duration::from_secs(120);
    loop {
        match child.try_wait() {
            Ok(Some(status)) if status.success() => {
                return rx.recv_timeout(Duration::from_secs(2)).ok()
                    .and_then(Result::ok).ok_or("Codex CLI の出力を読めません。");
            }
            Ok(Some(_)) => return Err("Codex CLI のプラグイン操作が失敗しました。通信、権限、codex plugin --help を確認してください。"),
            Ok(None) if Instant::now() < end => thread::sleep(Duration::from_millis(40)),
            _ => {
                #[cfg(unix)]
                let _ = Command::new("/bin/kill")
                    .args(["-KILL", "--", &format!("-{}",child.id())])
                    .stderr(Stdio::null()).status();
                let _ = child.kill();
                let _ = child.wait();
                return Err("Codex CLI の処理が時間内に完了しませんでした。");
            }
        }
    }
}

fn list(home: &Path, args: &[&str]) -> Result<serde_json::Value, &'static str> {
    let bytes = plugin(home, args)?;
    serde_json::from_slice(&bytes).map_err(|_| "プラグイン一覧を読み取れません。")
}

// Codex can also discover a same-named marketplace outside config.toml.
pub(super) fn check_market(home: &Path, registered: bool) -> Result<(), &'static str> {
    let info = list(home, &["marketplace", "list", "--json"])?;
    let entries = info["marketplaces"]
        .as_array()
        .ok_or("配布元の一覧を確認できません。")?;
    let mut matches = entries.iter().filter(|m| m["name"] == MARKET);
    match matches.next() {
        None if !registered => Ok(()),
        Some(m) if registered && matches.next().is_none()
            && m["marketplaceSource"]["sourceType"] == "git"
            && m["marketplaceSource"]["source"] == SOURCE => Ok(()),
        _ => Err("同名の配布元があるか、登録先が一致しません。codex plugin marketplace list で確認してください。"),
    }
}

fn pinned(p: &serde_json::Value) -> bool {
    let source = &p["source"];
    p["pluginId"] == PLUGIN
        && p["marketplaceSource"]["sourceType"] == "git"
        && p["marketplaceSource"]["source"] == SOURCE
        && source["source"] == "git-subdir"
        && source["url"] == SOURCE
        && matches!(source["path"].as_str(), Some("harness" | "./harness"))
        && source["sha"]
            .as_str()
            .is_some_and(|s| s.len() == 40 && s.bytes().all(|b| b.is_ascii_hexdigit()))
}

pub(super) fn check_payload(home: &Path) -> Result<(), &'static str> {
    let info = list(
        home,
        &["list", "--available", "--marketplace", MARKET, "--json"],
    )?;
    let entries = info["available"]
        .as_array()
        .ok_or("配布物の一覧を確認できません。")?;
    let mut matches = entries.iter().filter(|p| p["pluginId"] == PLUGIN);
    if matches.next().is_some_and(pinned) && matches.next().is_none() {
        Ok(())
    } else {
        Err("配布物の取得元と固定されたリビジョンを確認できません。")
    }
}

pub(super) fn installed(home: &Path) -> Result<bool, &'static str> {
    let info = list(home, &["list", "--marketplace", MARKET, "--json"])?;
    let list = info["installed"]
        .as_array()
        .ok_or("Codex CLI の版を確認してください。")?;
    Ok(list
        .iter()
        .any(|p| pinned(p) && p["enabled"] == true && p["installed"] == true))
}
