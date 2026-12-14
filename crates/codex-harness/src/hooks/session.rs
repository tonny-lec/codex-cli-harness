use super::target::Target;
use crate::cli::HookEvent;
use crate::hooks::{
    fallback_redaction_policy, record_telemetry, GitContext, HookInput, HookOutput, SessionState,
};
use crate::policy::Policy;
use std::path::Path;
use std::time::Instant;

/// Routing and measurement only. No role can waive a policy or authorize a tool.
pub(super) fn sol_worker(input: &HookInput) -> bool {
    std::env::var_os("SOL_ROLE").is_some_and(|s| s == "worker")
        || std::env::var_os("SOL_DEPTH").is_some_and(|s| s != "0")
        || std::env::var_os("SOL_PARENT_RUN_ID").is_some()
        || input
            .cwd
            .ancestors()
            .any(|p| p.join(".sol-worker").is_file())
}

/// The bridge owns the registration. Never render executable paths or text from it.
#[cfg(unix)]
pub(super) fn sol_enabled(input: &HookInput, home: &Path) -> bool {
    use std::os::unix::fs::MetadataExt;
    let dir = home.join("sol-bridge");
    if !dir.is_dir() || dir.is_symlink() {
        return false;
    }
    let Ok(meta) = input.cwd.metadata() else {
        return false;
    };
    let marker = dir.join(format!("{}-{}.json", meta.dev(), meta.ino()));
    if marker.is_symlink()
        || !marker
            .metadata()
            .is_ok_and(|info| info.is_file() && info.len() <= 8192)
    {
        return false;
    }
    let Some(config) = std::fs::read(&marker)
        .ok()
        .and_then(|raw| serde_json::from_slice::<serde_json::Value>(&raw).ok())
    else {
        return false;
    };
    // Old v1 registrations lack the canonical root. New ones also detect a renamed project.
    config.get("root").is_none_or(|value| {
        value.as_str().is_some_and(|bound| {
            input
                .cwd
                .canonicalize()
                .is_ok_and(|cwd| cwd == Path::new(bound))
        })
    })
}

#[cfg(not(unix))]
pub(super) fn sol_enabled(_: &HookInput, _: &Path) -> bool {
    false
}

pub(super) fn role(input: &HookInput, home: &Path) -> crate::telemetry::Role {
    use crate::telemetry::Role;
    if sol_worker(input) {
        Role::SolWorker
    } else if input.raw.get("agent_id").is_some_and(|id| !id.is_null()) {
        Role::CodexSubagent
    } else if sol_enabled(input, home) {
        Role::SolParent
    } else {
        Role::Standalone
    }
}

/// Handle `SessionStart`: inspect git/verify context, initialize session state, record telemetry.
pub fn handle_start(input: &HookInput, codex_home: &Path, started: Instant) -> HookOutput {
    let git_ctx = GitContext::for_tool(&input.cwd);
    let target = Target::resolve(&input.cwd, &git_ctx);
    let has_verify_script = matches!(&target, Ok(Some(t)) if t.script().is_file());
    let state = SessionState::new(input, &git_ctx, has_verify_script);
    let mut warning = None;
    if let Err(e) = state.save(codex_home) {
        warning = Some(format!(
            "codex-harness [SessionStart] warning: could not initialize state file: {e}"
        ));
    }

    let policy = Policy::load(codex_home).unwrap_or_else(|_| fallback_redaction_policy());
    let reason = match target {
        Err(code) => {
            warning = Some(format!(
                "codex-harness [SessionStart] {code}: verification target unavailable."
            ));
            code
        }
        Ok(None) => "NOT_A_GIT_REPO",
        _ if has_verify_script => "VERIFY_CONTRACT_FOUND",
        _ => "NO_VERIFY_CONTRACT",
    };

    record_telemetry(
        codex_home,
        &policy,
        &git_ctx,
        input,
        HookEvent::SessionStart,
        None,
        None,
        "allow",
        Some(reason.to_string()),
        started,
    );

    if role(input, codex_home) == crate::telemetry::Role::SolParent {
        let skill = if codex_home.ends_with("harness-plugin") {
            "$harness:sol"
        } else {
            "$sol"
        };
        let context = format!(
            "Sol parent mode here. Use {skill} for development, progress and resume. Delegate technical planning and work to Sol. Questions stay read-only. Verify scope and consent. Report stops and await explicit recovery approval. Never take over. Workers never delegate."
        );
        return HookOutput::json_stdout(
            serde_json::json!({
                "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}
            }),
            warning,
        );
    }
    match warning {
        Some(w) => HookOutput::allow_with_stderr(w),
        None => HookOutput::allow(),
    }
}

/// Handle `SessionEnd`: clean up session state file and record telemetry.
pub fn handle_end(input: &HookInput, codex_home: &Path, started: Instant) -> HookOutput {
    let git_ctx = GitContext::for_tool(&input.cwd);
    SessionState::remove(codex_home, &input.session_id);

    let policy = Policy::load(codex_home).unwrap_or_else(|_| fallback_redaction_policy());
    record_telemetry(
        codex_home,
        &policy,
        &git_ctx,
        input,
        HookEvent::SessionEnd,
        None,
        None,
        "allow",
        None,
        started,
    );

    HookOutput::allow()
}
