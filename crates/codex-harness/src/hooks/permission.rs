use crate::cli::HookEvent;
use crate::hooks::{
    fallback_redaction_policy, record_telemetry, GitContext, HookInput, HookOutput,
};
use crate::notify;
use crate::policy::Policy;
use std::path::Path;
use std::time::Instant;

/// Handle `PermissionRequest`: send a redacted OS notification and record telemetry.
pub fn handle(input: &HookInput, codex_home: &Path, started: Instant) -> HookOutput {
    let git_ctx = GitContext::for_tool(&input.tool_cwd());
    let policy = Policy::load(codex_home).unwrap_or_else(|_| fallback_redaction_policy());

    let sent = notify::send_notification("Codex Approval Needed", &input.permission_summary());
    let reason = if sent {
        "NOTIFIED"
    } else {
        "NOTIFY_UNAVAILABLE"
    };

    record_telemetry(
        codex_home,
        &policy,
        &git_ctx,
        input,
        HookEvent::PermissionRequest,
        input.tool_name(),
        input.command_head(),
        "info",
        Some(reason.to_string()),
        started,
    );

    HookOutput::allow()
}
