use std::fs::{self, File};
use std::io::Read;
use std::path::Path;

fn regular(path: impl AsRef<Path>) -> bool {
    fs::symlink_metadata(path).is_ok_and(|m| m.is_file())
}

fn contents(path: impl AsRef<Path>) -> Option<String> {
    const MAX_BYTES: u64 = 1024 * 1024;
    if !regular(&path) {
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
fn node_commands(root: &Path) -> Vec<String> {
    let Some(pkg) = contents(root.join("package.json"))
        .and_then(|s| serde_json::from_str::<serde_json::Value>(&s).ok())
    else {
        return Vec::new();
    };
    let manager = if regular(root.join("pnpm-lock.yaml")) {
        "pnpm"
    } else if regular(root.join("yarn.lock")) {
        "yarn"
    } else if regular(root.join("bun.lock")) || regular(root.join("bun.lockb")) {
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
        println!(
            "検証先の指定あり。外側で設定を維持し、suggest で開発先の検査候補を確認してください。"
        );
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
    let (root, script) = match codex_harness::hooks::target::project_layout(Path::new(".")) {
        Ok(layout) => layout,
        Err(code) => {
            eprintln!("{code}: .codex-harness-profile の開発先を確認してください。");
            return 2;
        }
    };
    if root == Path::new(".") && script == ".codex/verify.sh" {
        verification_hint();
    } else {
        println!("検証は外側の ./{script} から開発先を指定して実行します。");
    }
    let mut commands = node_commands(&root);
    if regular(root.join("Cargo.toml")) {
        commands.push("cargo test --workspace".into());
        commands.push("cargo build --workspace".into());
    }
    if regular(root.join("go.mod")) {
        commands.push("go test ./...".into());
    }
    if regular(root.join("pytest.ini"))
        || regular(root.join("pytest.toml"))
        || contents(root.join("pyproject.toml")).is_some_and(|s| s.contains("[tool.pytest"))
    {
        commands.push("python3 -m pytest".into());
    }
    if commands.is_empty() {
        println!("候補が見つかりません。CI と開発手順でテストコマンドを確認してください。");
    } else {
        println!("開発先で見つけた検査候補（未実行）");
        for cmd in commands {
            println!("  {cmd}");
        }
        println!("CI とスクリプトの内容を照合し、高速検査と全体検査を決めてください。");
    }
    0
}
