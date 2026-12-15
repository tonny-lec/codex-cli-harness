use super::target::Target;
use crate::cli::HookEvent;
use crate::hooks::{
    fallback_redaction_policy, record_telemetry, GitContext, HookInput, HookOutput, SessionState,
};
use crate::policy::Policy;
use std::path::Path;
use std::time::Instant;

/// Measurement only. No role can select a workflow, waive policy or authorize a tool.
pub(super) fn role(input: &HookInput) -> crate::telemetry::Role {
    use crate::telemetry::Role;
    if input.raw.get("agent_id").is_some_and(|id| !id.is_null()) {
        Role::CodexSubagent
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
