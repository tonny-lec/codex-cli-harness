use clap::{Args, Parser, Subcommand, ValueEnum};
use std::path::PathBuf;

#[derive(Debug, Parser)]
#[command(
    name = "codex-harness",
    version,
    about = "Deterministic user harness CLI for OpenAI Codex CLI"
)]
pub struct Cli {
    /// Override CODEX_HOME (defaults to $CODEX_HOME or ~/.codex)
    #[arg(long, global = true, value_name = "DIR")]
    pub codex_home: Option<PathBuf>,

    #[command(subcommand)]
    pub command: Command,
}

#[derive(Debug, Subcommand)]
pub enum Command {
    /// 対話形式で Codex にプラグインを登録する
    Setup(SetupArgs),
    /// プラグインの登録を解除する（設定と記録は保持）
    Uninstall(SetupArgs),
    /// プラグインの状態と次の手順を表示する
    Status,
    /// 現在のプロジェクトの検証候補を実行せずに表示する
    Suggest,
    /// 起動場所から開発先と検証スクリプトへの相対パスを JSON で表示する
    ProjectLayout,
    /// Run a Codex lifecycle hook (reads JSON from stdin)
    Hook(HookArgs),
    /// Manage isolated Git worktrees for parallel Codex sessions
    Worktree(WorktreeArgs),
    /// Validate Codex harness configuration, budgets, skills, and hook paths
    Validate(ValidateArgs),
    /// Diagnose local environment, symlinks, CLI dependencies, and notifications
    Doctor(DoctorArgs),
    /// Inspect and summarize redacted harness telemetry
    Telemetry(TelemetryArgs),
    /// Merge declarative config.base.toml into target config.toml without clobbering runtime state (preserves leading #:schema; drops other TOML comments)
    SyncConfig(SyncConfigArgs),
    /// Sol の送信先ファイルと入力、検査コマンドを現在のポリシーで判定する
    SolGuard,
}

#[derive(Debug, Args)]
pub struct HookArgs {
    #[arg(value_enum)]
    pub event: HookEvent,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, ValueEnum)]
pub enum HookEvent {
    #[value(name = "session-start")]
    SessionStart,
    #[value(name = "user-prompt-submit")]
    UserPromptSubmit,
    #[value(name = "pre-tool-use")]
    PreToolUse,
    #[value(name = "permission-request")]
    PermissionRequest,
    #[value(name = "post-tool-use")]
    PostToolUse,
    #[value(name = "stop")]
    Stop,
    #[value(name = "session-end")]
    SessionEnd,
}

impl HookEvent {
    pub fn as_str(&self) -> &'static str {
        match self {
            HookEvent::SessionStart => "SessionStart",
            HookEvent::UserPromptSubmit => "UserPromptSubmit",
            HookEvent::PreToolUse => "PreToolUse",
            HookEvent::PermissionRequest => "PermissionRequest",
            HookEvent::PostToolUse => "PostToolUse",
            HookEvent::Stop => "Stop",
            HookEvent::SessionEnd => "SessionEnd",
        }
    }
}

#[derive(Debug, Args)]
pub struct WorktreeArgs {
    #[command(subcommand)]
    pub subcommand: WorktreeSubcommand,
}

#[derive(Debug, Subcommand)]
pub enum WorktreeSubcommand {
    /// Create an isolated worktree under ../<repo>-wt/<branch>
    Create {
        /// Branch name to create or check out
        branch: String,
        /// Optional base git ref (e.g. main)
        #[arg(long)]
        base: Option<String>,
        /// Optional Codex CLI profile name (-p <profile>)
        #[arg(long)]
        profile: Option<String>,
        /// Launch `codex` inside the newly created worktree
        #[arg(long)]
        launch: bool,
    },
    /// List git worktrees and dirty status
    List {
        /// Output machine-readable JSON
        #[arg(long)]
        json: bool,
    },
    /// Safely remove a worktree (refuses dirty or unmerged unless --force-dirty)
    Clean {
        /// Branch name or worktree directory slug
        branch: String,
        /// Force removal even if uncommitted changes or unmerged commits exist
        #[arg(long)]
        force_dirty: bool,
    },
}

#[derive(Debug, Args)]
pub struct ValidateArgs {
    /// Enable strict external schema checks (including `codex --strict-config`)
    #[arg(long)]
    pub strict: bool,
}

#[derive(Debug, Args)]
pub struct DoctorArgs {
    /// Send a live test OS notification
    #[arg(long)]
    pub notify_test: bool,
    /// Output machine-readable JSON report
    #[arg(long)]
    pub json: bool,
}

#[derive(Debug, Args)]
pub struct TelemetryArgs {
    #[command(subcommand)]
    pub subcommand: TelemetrySubcommand,
}

#[derive(Debug, Subcommand)]
pub enum TelemetrySubcommand {
    /// Summarize recent hook and gate telemetry events
    Summary {
        /// Number of past days to aggregate
        #[arg(long, default_value_t = 30)]
        days: u32,
        /// Output machine-readable JSON
        #[arg(long)]
        json: bool,
    },
}

#[derive(Debug, Args)]
pub struct SyncConfigArgs {
    /// Path to declarative base config (e.g. codex/config.base.toml)
    #[arg(long, value_name = "FILE")]
    pub base: PathBuf,
    /// Target config.toml path (defaults to <codex_home>/config.toml)
    #[arg(long, value_name = "FILE")]
    pub target: Option<PathBuf>,
    /// Print merged TOML to stdout without modifying target
    #[arg(long)]
    pub dry_run: bool,
    /// Exit non-zero if target is missing base keys, drifted, or still a symlink
    #[arg(long)]
    pub check: bool,
}

#[derive(Debug, Args)]
pub struct SetupArgs {
    /// 変更予定を表示するだけで終了する
    #[arg(long, conflicts_with = "yes")]
    pub dry_run: bool,
    /// 対話での確認を省く（フックの信頼状態は変更しない）
    #[arg(long)]
    pub yes: bool,
}
