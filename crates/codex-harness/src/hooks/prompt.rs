use crate::cli::HookEvent;
use crate::hooks::{
    fallback_redaction_policy, record_telemetry, GitContext, HookInput, HookOutput, SessionState,
};
use crate::policy::Policy;
use crate::redact;
use chrono::Utc;
use serde_json::{json, Value};
use std::fs;
use std::path::Path;
use std::time::Instant;

const FOLLOWUP_STANCE_CONTEXT: &str = "Questions and doubts are not edit requests. Recheck primary evidence. Keep supported conclusions, correct proven errors, and apply new constraints only where relevant. / 質問と変更依頼を区別し、根拠を再確認する。";

/// Handle `UserPromptSubmit`: fail-closed on policy load and secrets, then inject Turn 2+ non-sycophancy stance context.
pub fn handle(input: &HookInput, codex_home: &Path, started: Instant) -> HookOutput {
    let git_ctx = GitContext::for_tool(&input.cwd);

    let policy = match Policy::load(codex_home) {
        Ok(p) => p,
        Err(e) => {
            let fallback = fallback_redaction_policy();
            record_telemetry(
                codex_home,
                &fallback,
                &git_ctx,
                input,
                HookEvent::UserPromptSubmit,
                None,
                None,
                "block",
                Some("POLICY_LOAD_FAILED".to_string()),
                started,
            );
            return HookOutput::block_exit2(format!(
                "codex-harness [UserPromptSubmit] blocked: failed to load harness-policy.toml ({e}). Run `codex-harness doctor` to diagnose."
            ));
        }
    };

    if let Some(prompt) = input.prompt_text() {
        if let Some(secret_match) = redact::find_secret_match(&prompt, &policy.secrets.regexes) {
            record_telemetry(
                codex_home,
                &policy,
                &git_ctx,
                input,
                HookEvent::UserPromptSubmit,
                None,
                None,
                "block",
                Some("SECRET_DETECTED".to_string()),
                started,
            );
            return HookOutput::block_exit2(format!(
                "codex-harness [UserPromptSubmit] blocked: potential secret detected ({secret_match}). Remove credentials or tokens before submitting."
            ));
        }
    }

    if policy.followup_stance.enabled && record_prompt(input, codex_home, &git_ctx) {
        record_telemetry(
            codex_home,
            &policy,
            &git_ctx,
            input,
            HookEvent::UserPromptSubmit,
            None,
            None,
            "inject",
            Some("FOLLOWUP_STANCE_INJECTED".to_string()),
            started,
        );
        return HookOutput::json_stdout(
            json!({
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": FOLLOWUP_STANCE_CONTEXT,
                }
            }),
            None,
        );
    }

    record_telemetry(
        codex_home,
        &policy,
        &git_ctx,
        input,
        HookEvent::UserPromptSubmit,
        None,
        None,
        "allow",
        None,
        started,
    );

    HookOutput::allow()
}

fn record_prompt(input: &HookInput, home: &Path, git: &GitContext) -> bool {
    let mut followup = false;
    if input.session_id != "unknown-session" {
        let mut state = SessionState::load_or_init(home, input, git);
        followup = state.prompt_turns > 0;
        state.prompt_turns = state.prompt_turns.saturating_add(1);
        state.last_updated_at = Utc::now().to_rfc3339();
        let _ = state.save(home);
    }
    followup
        || input
            .transcript_path()
            .is_some_and(|path| transcript_has_final_answer(&path) == Some(true))
}

fn transcript_has_final_answer(path: &Path) -> Option<bool> {
    use std::io::{BufRead, BufReader};
    let file = fs::File::open(path).ok()?;
    for line in BufReader::new(file).lines() {
        let line = line.ok()?;
        let Ok(item) = serde_json::from_str::<Value>(&line) else {
            continue;
        };
        if item.get("type").and_then(|v| v.as_str()) != Some("response_item") {
            continue;
        }
        let Some(payload) = item.get("payload").and_then(|v| v.as_object()) else {
            continue;
        };
        if payload.get("type").and_then(|v| v.as_str()) != Some("message") {
            continue;
        }
        if payload.get("role").and_then(|v| v.as_str()) == Some("assistant")
            && payload.get("phase").and_then(|v| v.as_str()) == Some("final_answer")
        {
            return Some(true);
        }
    }
    Some(false)
}
