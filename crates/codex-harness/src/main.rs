mod onboarding;

use clap::Parser;
use codex_harness::cli::{Cli, Command, HookEvent, TelemetrySubcommand, WorktreeSubcommand};
use codex_harness::{
    doctor, hooks, resolve_codex_home, sync_config, telemetry, validate, worktree,
};

fn main() {
    let default_hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        default_hook(info);
    }));

    let cli = Cli::parse();
    let codex_home = resolve_codex_home(cli.codex_home.as_deref());

    if !codex_home.is_absolute() && !matches!(cli.command, Command::Suggest) {
        eprintln!("codex-harness: set an absolute CODEX_HOME or HOME before starting.");
        std::process::exit(2);
    }

    let exit_code = match cli.command {
        Command::Setup(args) => onboarding::manage(&codex_home, args, false),
        Command::Uninstall(args) => onboarding::manage(&codex_home, args, true),
        Command::Status => onboarding::status(&codex_home),
        Command::Suggest => onboarding::suggest::print_suggestions(),
        Command::ProjectLayout => match hooks::target::project_layout(std::path::Path::new(".")) {
            Ok((project, verify)) => {
                println!(
                    "{}",
                    serde_json::json!({"project_rel": project, "verify": verify})
                );
                0
            }
            Err(code) => {
                eprintln!("{code}: check .codex-harness-profile");
                2
            }
        },
        Command::SolGuard => hooks::pre_tool::sol_guard(&codex_home),
        Command::Hook(args) => {
            let event = args.event;
            let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                hooks::run_hook(event, &codex_home)
            }));
            match result {
                Ok(code) => code,
                Err(_) => {
                    match event {
                        HookEvent::PreToolUse | HookEvent::UserPromptSubmit => {
                            eprintln!("codex-harness: internal panic during security hook; failing closed");
                            2
                        }
                        _ => {
                            eprintln!("codex-harness: internal panic during hook execution");
                            1
                        }
                    }
                }
            }
        }
        Command::Worktree(args) => match args.subcommand {
            WorktreeSubcommand::Create {
                branch,
                base,
                profile,
                launch,
            } => worktree::cmd_create(&branch, base.as_deref(), profile.as_deref(), launch),
            WorktreeSubcommand::List { json } => worktree::cmd_list(json),
            WorktreeSubcommand::Clean {
                branch,
                force_dirty,
            } => worktree::cmd_clean(&branch, force_dirty),
        },
        Command::Validate(args) => validate::cmd_validate(&codex_home, args.strict),
        Command::Doctor(args) => doctor::cmd_doctor(&codex_home, args.notify_test, args.json),
        Command::Telemetry(args) => match args.subcommand {
            TelemetrySubcommand::Summary { days, json } => {
                telemetry::cmd_summary(&codex_home, days, json)
            }
        },
        Command::SyncConfig(args) => sync_config::cmd_sync_config(
            &codex_home,
            &args.base,
            args.target.as_deref(),
            args.dry_run,
            args.check,
        ),
    };

    std::process::exit(exit_code);
}
