use std::fs::{self, File};
use std::io::Read;
use std::path::Path;

fn regular(path: &str) -> bool {
    fs::symlink_metadata(path).is_ok_and(|m| m.is_file())
}

fn contents(path: &str) -> Option<String> {
    const MAX_BYTES: u64 = 1024 * 1024;
    if !regular(path) {
        return None;
    }
    let mut body = String::new();
    File::open(path)
        .ok()?
        .take(MAX_BYTES + 1)
        .read_to_string(&mut body)
        .ok()?;
    (body.len() as u64 <= MAX_BYTES).then_some(body)
}

/// Only print fixed command names. Never display a project's script body or execute it.
fn node_commands() -> Vec<String> {
    let Some(pkg) =
        contents("package.json").and_then(|s| serde_json::from_str::<serde_json::Value>(&s).ok())
    else {
        return Vec::new();
    };
    let manager = if regular("pnpm-lock.yaml") {
        "pnpm"
    } else if regular("yarn.lock") {
        "yarn"
    } else if regular("bun.lock") || regular("bun.lockb") {
        "bun"
    } else {
        "npm"
    };
    ["lint", "typecheck", "test", "build"]
        .into_iter()
        .filter(|name| {
            pkg["scripts"][*name]
                .as_str()
                .is_some_and(|s| !s.trim().is_empty() && !s.contains("no test specified"))
        })
        .map(|name| format!("{manager} run {name}"))
        .collect()
}

pub(super) fn verification_hint() {
    let script = ".codex/verify.sh";
    if Path::new(".codex-harness-profile")
        .symlink_metadata()
        .is_ok()
    {
        println!("検証先の指定あり。外側で設定を維持し、検査候補は開発先で確認してください。");
    } else if Path::new(".codex").is_symlink() || Path::new(script).is_symlink() {
        println!("検証先にリンクがあります。参照先を確認してください。");
    } else if regular(script) {
        if contents(script).is_some_and(|body| {
            body.trim()
                == include_str!("../../../../templates/project-codex/.codex/verify.sh").trim()
                || body.trim()
                    == include_str!("../../../../tests/fixtures/empty-verify-v1.txt").trim()
        }) {
            println!(
                "検証は未設定です。ひな型の --fast と --full を実際の検査に置き換えてください。"
            );
        } else {
            println!("既存の .codex/verify.sh があります。内容と実行結果は未確認です。");
        }
    } else {
        println!("この場所の検証は未設定です。Codex で $harness:project-init を指定できます。");
    }
}

pub fn print_suggestions() -> i32 {
    verification_hint();
    let mut commands = node_commands();
    if regular("Cargo.toml") {
        commands.push("cargo test --workspace".into());
        commands.push("cargo build --workspace".into());
    }
    if regular("go.mod") {
        commands.push("go test ./...".into());
    }
    if regular("pytest.ini")
        || regular("pytest.toml")
        || contents("pyproject.toml").is_some_and(|s| s.contains("[tool.pytest"))
    {
        commands.push("python3 -m pytest".into());
    }
    if commands.is_empty() {
        println!("候補が見つかりません。CI と開発手順でテストコマンドを確認してください。");
    } else {
        println!("現在のフォルダーで見つけた検査候補（未実行）");
        for cmd in commands {
            println!("  {cmd}");
        }
        println!("CI とスクリプトの内容を照合し、高速検査と全体検査を決めてください。");
    }
    0
}
