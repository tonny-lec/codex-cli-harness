mod client;
pub mod suggest;

use client::{check_market, check_payload, installed, plugin};
use codex_harness::cli::SetupArgs;
use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use toml::Table;

const MARKET: &str = "codex-cli-harness";
const PLUGIN: &str = "harness@codex-cli-harness";
const REPOSITORY: &str = "tonny-lec/codex-cli-harness";
const SOURCE: &str = "https://github.com/tonny-lec/codex-cli-harness.git";

struct Registration {
    original: Option<String>,
    marketplace: bool,
    enabled: Option<bool>,
    other_plugins: bool,
}

fn optional_config(path: &Path) -> Result<Option<String>, &'static str> {
    match fs::symlink_metadata(path) {
        Ok(m) if m.is_symlink() => Err("config.toml がリンクです。設定の実体を確認してください。"),
        Ok(m) if m.is_file() && m.len() <= 4 * 1024 * 1024 => fs::read_to_string(path)
            .map(Some)
            .map_err(|_| "config.toml を読み取れません。"),
        Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(None),
        _ => Err("config.toml の種類・大きさ・権限を確認してください。"),
    }
}

fn registration(home: &Path) -> Result<Registration, &'static str> {
    let original = optional_config(&home.join("config.toml"))?;
    let config: Table = toml::from_str(original.as_deref().unwrap_or(""))
        .map_err(|_| "config.toml の形式を確認してください。")?;
    let marketplace = config.get("marketplaces").and_then(|t| t.get(MARKET));
    if let Some(m) = marketplace {
        if m.get("source").and_then(|v| v.as_str()) != Some(SOURCE)
            || m.get("source_type").and_then(|v| v.as_str()) != Some("git")
        {
            return Err("同名の別の配布元があります。変更せず終了しました。");
        }
    }
    let plugins = config.get("plugins").and_then(|p| p.as_table());
    let enabled = match plugins.and_then(|p| p.get(PLUGIN)) {
        None => None,
        Some(p) => Some(
            p.get("enabled")
                .and_then(|v| v.as_bool())
                .ok_or("同名のプラグイン設定を確認してください。")?,
        ),
    };
    if enabled.is_some() && marketplace.is_none() {
        return Err("同名のプラグインの配布元を確認できません。");
    }
    let other_plugins = plugins.is_some_and(|p| {
        p.keys()
            .any(|k| k != PLUGIN && k.ends_with(&format!("@{MARKET}")))
    });
    Ok(Registration {
        original,
        marketplace: marketplace.is_some(),
        enabled,
        other_plugins,
    })
}

fn legacy_present(home: &Path, state: &Registration) -> Result<bool, &'static str> {
    let path = home.join("hooks.json");
    let hooks = match fs::metadata(&path) {
        Ok(m) if m.is_file() && m.len() <= 4 * 1024 * 1024 => {
            fs::read_to_string(path).map_err(|_| "既存の hooks.json を確認できません。")?
        }
        Err(e) if e.kind() == io::ErrorKind::NotFound && !path.is_symlink() => String::new(),
        _ => return Err("既存の hooks.json を確認できません。"),
    };
    Ok([hooks.as_str(), state.original.as_deref().unwrap_or("")]
        .iter()
        .any(|s| {
            s.replace(['\\', '"', '\''], "")
                .contains("codex-harness hook ")
        }))
}

fn private_dir(dir: &Path) -> io::Result<()> {
    let mut builder = fs::DirBuilder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder.recursive(true).create(dir)?;
    let metadata = fs::symlink_metadata(dir)?;
    if !metadata.is_dir() {
        return Err(io::ErrorKind::InvalidInput.into());
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        if metadata.permissions().mode() & 0o077 != 0 {
            return Err(io::ErrorKind::PermissionDenied.into());
        }
    }
    Ok(())
}

fn save_new(path: &Path, data: &[u8]) -> io::Result<()> {
    let mut opts = OpenOptions::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        opts.mode(0o600);
    }
    let mut file = opts.write(true).create_new(true).open(path)?;
    file.write_all(data)?;
    file.sync_all()
}

fn backup(dir: &Path, state: &Registration) -> Result<(), &'static str> {
    private_dir(dir).map_err(|_| {
        "退避先 harness-setup を確認してください。本人専用のディレクトリが必要です。"
    })?;
    if let Some(raw) = &state.original {
        let name = format!(
            "before-{}-{}.toml",
            chrono::Utc::now().format("%Y%m%dT%H%M%S%f"),
            std::process::id()
        );
        save_new(&dir.join(&name), raw.as_bytes()).map_err(|_| "設定を退避できませんでした。")?;
        println!("退避先　<CODEX_HOME>/harness-setup/{name}（共有しないでください）");
    }
    Ok(())
}

fn confirm() -> bool {
    print!("続けますか？ [y/N] ");
    let mut answer = String::new();
    io::stdout().flush().is_ok()
        && io::stdin().read_line(&mut answer).is_ok()
        && matches!(
            answer.trim().to_ascii_lowercase().as_str(),
            "y" | "yes" | "はい"
        )
}

fn next_steps() {
    println!("新しい Codex セッションで /hooks を開き、実行内容と信頼状態を確認してください。");
    println!("プロジェクトの検証を設定するには $harness:project-init を指定します。");
}

fn rollback(home: &Path, added_market: bool, added_plugin: bool) -> Result<(), &'static str> {
    // Use the supported removal commands, never restore a whole config over unrelated edits.
    if added_plugin {
        plugin(home, &["remove", PLUGIN])?;
    }
    if added_market && !registration(home)?.other_plugins {
        plugin(home, &["marketplace", "remove", MARKET])?;
    }
    Ok(())
}

fn install(home: &Path, state: &Registration, owner: &Path) -> Result<(), &'static str> {
    let mut added_market = false;
    let mut added_plugin = false;
    let result = (|| {
        if !state.marketplace {
            plugin(home, &["marketplace", "add", REPOSITORY])?;
            added_market = true;
        }
        let current = registration(home)?;
        if !current.marketplace || current.enabled.is_some() {
            return Err("配布元の登録中に設定が変わりました。状態を確認してください。");
        }
        check_payload(home)?;
        plugin(home, &["add", PLUGIN])?;
        added_plugin = true;
        if !installed(home)? {
            return Err("プラグインの有効化を確認できません。");
        }
        if added_market {
            save_new(owner, SOURCE.as_bytes()).map_err(|_| "登録記録を保存できません。")?;
        }
        Ok(())
    })();
    if let Err(problem) = result {
        if rollback(home, added_market, added_plugin).is_err() {
            return Err("導入に失敗し、自動復元も完了していません。codex plugin list と退避した設定を確認してください。");
        }
        return Err(problem);
    }
    println!("プラグインを有効にしました。");
    next_steps();
    Ok(())
}

fn change(home: &Path, args: SetupArgs, remove: bool) -> Result<(), &'static str> {
    let state = registration(home)?;
    let dir = home.join("harness-setup");
    let owner = dir.join("marketplace-owned");
    if dir.is_symlink() || owner.is_symlink() {
        return Err("退避先がリンクです。処理を中止しました。");
    }
    let owned = match fs::symlink_metadata(&owner) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => false,
        Ok(m)
            if m.is_file()
                && m.len() == SOURCE.len() as u64
                && fs::read_to_string(&owner).is_ok_and(|s| s == SOURCE) =>
        {
            true
        }
        _ => return Err("退避先の登録記録を確認できません。変更せず終了しました。"),
    };
    if remove {
        if state.enabled.is_none() && !(owned && state.marketplace) {
            println!("プラグインは未導入です。変更はありません。");
            return Ok(());
        }
        println!("{PLUGIN} を解除します。検証ファイル、設定の退避、ユーザーの記録は削除しません。");
        if owned && !state.other_plugins {
            println!("セットアップで追加した配布元も解除します。");
        }
    } else {
        if legacy_present(home, &state)? {
            return Err("従来のフックと二重になるため中止しました。導入ガイドの移行手順を確認してください。");
        }
        if state.enabled == Some(false) {
            return Err("プラグインは無効に設定されています。/plugins で確認してください。");
        }
        if state.enabled == Some(true) {
            if !args.dry_run && !installed(home)? {
                return Err(
                    "登録済みですが、配布物を確認できません。/plugins で状態を確認してください。",
                );
            }
            println!("登録済みです。codex-harness status で状態を確認してください。");
            return Ok(());
        }
        println!("配布元　{REPOSITORY}\n登録先　{PLUGIN}\n既存設定を退避し、Codex CLI でプラグインを追加します。モデル・権限やフックの信頼状態は変更しません。");
    }
    if args.dry_run {
        println!("プレビューのみ。変更はありません。");
        return Ok(());
    }
    if !args.yes && !confirm() {
        return Err("変更を取り消しました。");
    }
    if optional_config(&home.join("config.toml"))? != state.original {
        return Err("確認中に設定が変わりました。もう一度確認してください。");
    }
    backup(&dir, &state)?;
    check_market(home, state.marketplace)?;
    if remove {
        if state.enabled.is_some() {
            plugin(home, &["remove", PLUGIN])?;
        }
        if owned && !state.other_plugins {
            plugin(home, &["marketplace", "remove", MARKET])?;
        }
        if owned {
            fs::remove_file(owner).map_err(|_| "登録記録を片付けられませんでした。")?;
        }
        println!("解除しました。新しい Codex セッションで確認してください。");
        return Ok(());
    }
    if owned && !state.marketplace {
        fs::remove_file(&owner).map_err(|_| "古い登録記録を片付けられませんでした。")?;
    }
    install(home, &state, &owner)
}

fn report(result: Result<(), &'static str>) -> i32 {
    match result {
        Ok(()) => 0,
        Err(message) => {
            eprintln!("{message}");
            1
        }
    }
}

pub fn manage(home: &Path, args: SetupArgs, remove: bool) -> i32 {
    let home: PathBuf = match std::path::absolute(home) {
        Ok(p) => p,
        Err(_) => return report(Err("設定先を特定できません。")),
    };
    report(change(&home, args, remove))
}

pub fn status(home: &Path) -> i32 {
    let result = installed(home).and_then(|ok| {
        if !ok {
            return Err("有効なプラグインを確認できません。codex-harness setup または /plugins を確認してください。");
        }
        println!("プラグイン登録済み　{PLUGIN}");
        next_steps();
        suggest::verification_hint();
        Ok(())
    });
    report(result)
}
