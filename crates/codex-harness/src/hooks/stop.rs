use super::target::{id, RepoStatus, Target};
use super::verify::run_verify_script;
use crate::hooks::{fallback_redaction_policy, GitContext, HookInput, HookOutput, SessionState};
use crate::notify;
use crate::policy::{Policy, StopGuardPolicy};
use crate::redact;
use crate::telemetry::{self, TelemetryEvent, Verification};
use chrono::Utc;
use regex::Regex;
use serde_json::json;
use std::collections::BTreeMap;
use std::fs;
use std::path::Path;
use std::process::Command;
use std::sync::OnceLock;
use std::time::{Duration, Instant};

const HARNESS_FILES: &[&str] = &["AGENTS.md", "CLAUDE.md", "CONVENTIONS.md"];
const HARNESS_DIRS: &[&str] = &[".codex", ".agents"];
const CODE_EXTENSIONS: &[&str] = &["py", "ts", "tsx", "js", "jsx", "rs", "go", "sh"];
const MAX_UNTRACKED_INSPECT_BYTES: u64 = 256_000;

fn suppression_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(
            r"(?:(?:#|//|/\*)\s*(?:noqa\b|type:\s*ignore\b|@ts-ignore\b|@ts-nocheck\b|@ts-expect-error\b|eslint-disable\b|biome-ignore\b|nolint\b)|^\s*#\[allow\()",
        )
        .expect("suppression regex must compile")
    })
}

fn local_path_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r#"(?:^|[\s"'(\[])(?:/Users/|/home/|/private/tmp/)"#)
            .expect("local path regex must compile")
    })
}

fn legacy_test_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(
            r"(?:^|/)(?:test_[^/]+\.py|[^/]+_test\.py|[^/]+\.(?:test|spec)\.[^/]+|tests/|__tests__/)",
        )
        .expect("legacy test regex must compile")
    })
}

/// Stop controls turn continuation. Only an executed check with stable inputs
/// provides passing evidence. No other release path implies success.
pub fn handle(input: &HookInput, codex_home: &Path, started: Instant) -> HookOutput {
    let policy = Policy::load(codex_home);
    let policy_invalid = policy.is_err();
    let mut stop = Stop {
        home: codex_home,
        input,
        git: GitContext::for_tool(&input.cwd),
        policy: policy.unwrap_or_else(|_| fallback_redaction_policy()),
        started,
        command: None,
        evidence: Verification::default(),
    };
    if policy_invalid {
        return stop.warn(
            "POLICY_LOAD_FAILED",
            "unknown",
            "Could not load harness-policy.toml. Run codex-harness doctor.",
        );
    }
    if input.stop_hook_active() {
        reset_stop_blocks(codex_home, &input.session_id);
        return stop.warn(
            "STOP_HOOK_ACTIVE_LOOP_GUARD",
            "not_run",
            "stop_hook_active is true. Releasing the turn without re-verifying.",
        );
    }
    let target = match Target::resolve(&input.cwd, &stop.git) {
        Ok(Some(t)) => t,
        Ok(None) => {
            return stop.finish(
                "allow",
                "NOT_A_GIT_REPO",
                "not_applicable",
                HookOutput::allow(),
            )
        }
        Err(code) => {
            return stop.warn(
                code,
                "unknown",
                "Check the verification target and .codex-harness-profile.",
            )
        }
    };
    stop.evidence.target_id = Some(id(&target.repos));
    let statuses = match target.status() {
        Ok(statuses) => statuses,
        Err(code) => {
            return stop.warn(
                code,
                "unknown",
                "Git status unavailable. Verification did not run.",
            )
        }
    };
    let protected = stop.policy.protected_path_matcher();
    if statuses
        .iter()
        .flat_map(|s| &s.entries)
        .any(|(_, rel)| protected(rel))
    {
        return stop.warn(
            "VERIFY_INPUT_UNKNOWN",
            "unknown",
            "Protected changes cannot be inspected. Check the final changes manually.",
        );
    }
    if stop.policy.stop_guard.enabled {
        let mut findings = Vec::new();
        for status in &statuses {
            match inspect_repo_stop_guard(
                status,
                target.legacy,
                target.nested(),
                &stop.policy.stop_guard,
            ) {
                Ok(items) => findings.extend(items),
                Err(_) => {
                    return stop.warn(
                        "GIT_DIFF_FAILED",
                        "unknown",
                        "Cannot inspect changes. Check the final diff manually.",
                    )
                }
            }
        }
        if !findings.is_empty() {
            stop.command = Some("stop_guard".into());
            let detail = redact::redact_text(&findings.join("\n"), &stop.policy.secrets.regexes);
            return stop.block(
                "STOP_GUARD_VIOLATION",
                "not_run",
                "Stop guard violation",
                &detail,
            );
        }
    }
    if stop.policy.stop_gate.require_git_dirty_to_verify
        && statuses.iter().all(|s| s.entries.is_empty())
    {
        reset_stop_blocks(codex_home, &input.session_id);
        return stop.finish("allow", "CLEAN_TREE", "not_run", HookOutput::allow());
    }
    let script = target.script();
    let rel = target.script_rel();
    if !script.is_file() {
        return stop.warn(
            "NO_VERIFY_CONTRACT",
            "not_run",
            &format!("no {rel} found. Verification did not run."),
        );
    }
    stop.evidence = match target.evidence(&statuses, &protected) {
        Ok(v) => v,
        Err(_) => {
            return stop.warn(
                "VERIFY_INPUT_UNKNOWN",
                "unknown",
                "Could not identify verification inputs. Check the final changes manually.",
            )
        }
    };
    let command = format!("./{rel} --fast");
    stop.command = Some(command.clone());
    // Recognize only the exact old stock script. A real project may legitimately
    // emit no output or run a lint check with zero findings.
    const OLD_TEMPLATE: &[u8] = include_bytes!("../../../../tests/fixtures/empty-verify-v1.txt");
    if script
        .metadata()
        .is_ok_and(|m| m.len() == OLD_TEMPLATE.len() as u64)
        && fs::read(&script).is_ok_and(|bytes| bytes == OLD_TEMPLATE)
    {
        return stop.unconfigured(rel);
    }
    let result = run_verify_script(
        &script,
        &target.root,
        Duration::from_secs(stop.policy.stop_gate.verify_timeout_secs),
        &stop.policy.secrets.regexes,
    );
    if result.unconfigured {
        return stop.unconfigured(rel);
    }
    let current = Target::resolve(&input.cwd, &stop.git).ok().flatten();
    let after = current.and_then(|t| t.evidence(&t.status().ok()?, &protected).ok());
    stop.evidence.changed = after.map(|after| after != stop.evidence);
    if !result.passed {
        let (code, kind) = if result.timed_out {
            ("VERIFY_TIMEOUT", "timed out")
        } else {
            ("VERIFY_FAILED", "failed")
        };
        return stop.block(
            code,
            "failed",
            &format!("Verification ({command}) {kind}"),
            &result.output_tail,
        );
    }
    match stop.evidence.changed {
        Some(true) => {
            return stop.block(
                "VERIFY_INPUT_CHANGED",
                "unknown",
                "Verification inputs changed",
                "Inspect the final diff and rerun verification on stable inputs.",
            )
        }
        None => {
            return stop.warn(
                "VERIFY_INPUT_UNKNOWN",
                "unknown",
                "Could not confirm inputs after verification. Check the final diff.",
            )
        }
        Some(false) => (),
    }
    reset_stop_blocks(codex_home, &input.session_id);
    notify::send_notification("Codex verification", &format!("{command} passed."));
    stop.finish("allow", "VERIFY_PASSED", "passed", HookOutput::allow())
}

struct Stop<'a> {
    home: &'a Path,
    input: &'a HookInput,
    git: GitContext,
    policy: Policy,
    started: Instant,
    command: Option<String>,
    evidence: Verification,
}

impl Stop<'_> {
    fn finish(
        mut self,
        decision: &str,
        reason: &str,
        outcome: &str,
        mut output: HookOutput,
    ) -> HookOutput {
        self.evidence.outcome = outcome.into();
        let event = TelemetryEvent {
            ts: Utc::now().to_rfc3339(),
            session_id: self.input.session_id.clone(),
            repo: id(&self.git.repo_root),
            branch: id(&self.git.branch),
            is_worktree: self.git.is_worktree,
            event: "Stop".into(),
            tool: None,
            command_head: self.command,
            decision: decision.into(),
            reason_code: Some(reason.into()),
            duration_ms: self.started.elapsed().as_millis() as u64,
            verification: Some(self.evidence),
        };
        let role = super::session::role(self.input, self.home);
        if telemetry::append_for_role(self.home, &event, &self.policy, role).is_err() {
            output
                .stderr
                .get_or_insert_with(String::new)
                .push_str(" Could not save verification telemetry.");
        }
        output
    }

    fn unconfigured(self, rel: &str) -> HookOutput {
        reset_stop_blocks(self.home, &self.input.session_id);
        let message = format!("{rel} is unconfigured. Set real project checks and confirm a failing and passing example.");
        self.finish(
            "warn",
            "VERIFY_UNCONFIGURED",
            "not_run",
            HookOutput::json_stdout(json!({"systemMessage": message}), Some(message)),
        )
    }

    fn warn(self, reason: &str, outcome: &str, message: &str) -> HookOutput {
        self.finish(
            "warn",
            reason,
            outcome,
            HookOutput::allow_with_stderr(format!("codex-harness [Stop] {reason}: {message}")),
        )
    }

    fn block(self, code: &str, outcome: &str, summary: &str, detail: &str) -> HookOutput {
        let mut state = SessionState::load_or_init(self.home, self.input, &self.git);
        let max = self.policy.stop_gate.max_blocks_per_turn;
        let release = state.stop_blocks >= max;
        state.stop_blocks = if release { 0 } else { state.stop_blocks + 1 };
        state.last_updated_at = Utc::now().to_rfc3339();
        state.last_verify_error = Some(code.into());
        if state.save(self.home).is_err() {
            return self.warn(
                "STOP_STATE_SAVE_FAILED",
                outcome,
                "failed to persist stop block counter. Check the final changes manually.",
            );
        }
        if release {
            notify::send_notification(
                "Codex needs attention",
                "Review the verification result in Codex.",
            );
            return self.warn(
                "STOP_MAX_BLOCKS_REACHED",
                outcome,
                &format!("{summary}. Reached max_blocks_per_turn ({max}). Review manually."),
            );
        }
        let reason = format!("{summary} (block {}/{max}).\n{detail}", state.stop_blocks);
        self.finish(
            "block",
            code,
            outcome,
            HookOutput::json_stdout(json!({"decision":"block","reason":reason}), None),
        )
    }
}

fn inspect_repo_stop_guard(
    status: &RepoStatus,
    legacy: bool,
    is_nested: bool,
    cfg: &StopGuardPolicy,
) -> std::io::Result<Vec<String>> {
    let repo = &status.repo;
    let entries = &status.entries;
    if entries.is_empty() {
        return Ok(Vec::new());
    }

    let mut findings = Vec::new();
    let repo_label = repo.file_name().and_then(|n| n.to_str()).unwrap_or("repo");

    if is_nested && cfg.check_nested_repo_pollution {
        let new_paths: Vec<&str> = entries
            .iter()
            .filter(|(code, _)| code == "??" || code.contains('A'))
            .map(|(_, rel)| rel.as_str())
            .collect();

        let harness_hits: Vec<&str> = new_paths
            .iter()
            .copied()
            .filter(|rel| is_harness_pollution_path(rel))
            .collect();
        if !harness_hits.is_empty() {
            findings.push(format!(
                "Harness config files added inside nested dev repo `{repo_label}`: {}. Move them to the outer harness root.",
                harness_hits.join(", ")
            ));
        }

        if legacy {
            let legacy_hits: Vec<&str> = new_paths
                .iter()
                .copied()
                .filter(|rel| {
                    Path::new(rel).file_name().and_then(|n| n.to_str()) == Some("README.md")
                        || legacy_test_regex().is_match(rel)
                })
                .collect();
            if !legacy_hits.is_empty() {
                findings.push(format!(
                    "Legacy-profile tests or README added inside dev repo `{repo_label}`: {}. Move them to outer harness tests.",
                    legacy_hits.join(", ")
                ));
            }
        }
    }

    if cfg.check_suppressions || cfg.check_local_paths {
        let added = collect_added_lines_by_file(status)?;
        let mut suppressions = Vec::new();
        let mut local_paths = Vec::new();

        for (rel, lines) in &added {
            if !is_code_path(rel) {
                continue;
            }
            for line in lines {
                if cfg.check_suppressions && suppression_regex().is_match(line) {
                    suppressions.push(rel.as_str());
                }
                if cfg.check_local_paths && local_path_regex().is_match(line) {
                    local_paths.push(rel.as_str());
                }
            }
        }

        if !suppressions.is_empty() {
            let shown: Vec<&str> = suppressions.iter().copied().take(3).collect();
            findings.push(format!(
                "New suppression directives (Rule Beating) added: {}. Remove suppressions and fix root causes.",
                shown.join("; ")
            ));
        }
        if !local_paths.is_empty() {
            let shown: Vec<&str> = local_paths.iter().copied().take(3).collect();
            findings.push(format!(
                "Machine-local absolute paths added in code: {}. Replace with relative paths or env vars.",
                shown.join("; ")
            ));
        }
    }

    Ok(findings)
}

fn is_harness_pollution_path(rel: &str) -> bool {
    let p = Path::new(rel);
    if let Some(name) = p.file_name().and_then(|n| n.to_str()) {
        if HARNESS_FILES.contains(&name) {
            return true;
        }
    }
    if let Some(first) = p.components().next() {
        if let Some(s) = first.as_os_str().to_str() {
            if HARNESS_DIRS.contains(&s) {
                return true;
            }
        }
    }
    false
}

fn is_code_path(rel: &str) -> bool {
    Path::new(rel)
        .extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| CODE_EXTENSIONS.contains(&ext))
}

fn collect_added_lines_by_file(
    status: &RepoStatus,
) -> std::io::Result<BTreeMap<String, Vec<String>>> {
    let mut by_file: BTreeMap<String, Vec<String>> = BTreeMap::new();
    let repo = &status.repo;
    let entries = &status.entries;
    let has_head = status.head != "(initial)";
    if has_head
        && entries
            .iter()
            .any(|(code, rel)| code != "??" && is_code_path(rel))
    {
        let diff = Command::new("git")
            .arg("-C")
            .arg(repo)
            .args([
                "-c",
                "core.quotePath=false",
                "diff",
                "--no-ext-diff",
                "--no-textconv",
                "--no-color",
                "--no-renames",
                "--src-prefix=a/",
                "--dst-prefix=b/",
                "-U0",
                "HEAD",
                "--",
                ".",
                ":!*__pycache__*",
                ":!*.pyc",
            ])
            .output()?;
        if !diff.status.success() {
            return Err(std::io::Error::other("Git diff failed"));
        }
        let mut current_file = None;
        for line in String::from_utf8_lossy(&diff.stdout).lines() {
            if let Some(rest) = line.strip_prefix("+++ b/") {
                current_file = Some(rest.trim_end_matches('\t').to_string());
            } else if line.starts_with("diff --git ") {
                current_file = None;
            } else if let (Some(rel), Some(added)) = (&current_file, line.strip_prefix('+')) {
                by_file
                    .entry(rel.clone())
                    .or_default()
                    .push(added.to_string());
            }
        }
    }
    for (code, rel) in entries {
        if (code == "??" || !has_head) && is_code_path(rel) {
            let fpath = repo.join(rel);
            let Ok(meta) = fs::symlink_metadata(&fpath) else {
                continue;
            };
            if !meta.is_file() || meta.len() > MAX_UNTRACKED_INSPECT_BYTES {
                continue;
            }
            if let Ok(content) = fs::read_to_string(&fpath) {
                by_file
                    .entry(rel.clone())
                    .or_default()
                    .extend(content.lines().map(ToString::to_string));
            }
        }
    }

    Ok(by_file)
}

fn reset_stop_blocks(codex_home: &Path, session_id: &str) {
    if let Some(mut state) = SessionState::load(codex_home, session_id) {
        if state.stop_blocks != 0 || state.last_verify_error.is_some() {
            state.stop_blocks = 0;
            state.last_verify_error = None;
            state.last_updated_at = Utc::now().to_rfc3339();
            let _ = state.save(codex_home);
        }
    }
}
