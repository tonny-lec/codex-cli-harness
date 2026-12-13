use crate::cli::HookEvent;
use crate::hooks::{
    fallback_redaction_policy, is_shell_tool_name, record_telemetry, GitContext, HookInput,
    HookOutput,
};
use crate::policy::Policy;
use crate::redact;
use serde_json::json;
use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

#[derive(Debug, Clone)]
struct RuleBeatingHit {
    source: String,
    pattern: String,
}

/// Handle `PostToolUse`: fast (<800ms) Rule Beating scan on newly added lines,
/// fail-open targeted formatting if available, and telemetry recording.
pub fn handle(input: &HookInput, codex_home: &Path, started: Instant) -> HookOutput {
    let git_ctx = GitContext::for_tool(&input.cwd);
    let tool = input.tool_name();
    let cmd_head = input.command_head();

    let policy = match Policy::load(codex_home) {
        Ok(p) => p,
        Err(e) => {
            let fallback = fallback_redaction_policy();
            record_telemetry(
                codex_home,
                &fallback,
                &git_ctx,
                input,
                HookEvent::PostToolUse,
                tool,
                cmd_head,
                "warn",
                Some("POLICY_LOAD_FAILED".to_string()),
                started,
            );
            return HookOutput::allow_with_stderr(format!(
                "codex-harness [PostToolUse] warning: failed to load harness-policy.toml ({e}); skipping checks."
            ));
        }
    };

    if tool.as_deref().map(is_readonly_tool_name).unwrap_or(false) {
        record_telemetry(
            codex_home,
            &policy,
            &git_ctx,
            input,
            HookEvent::PostToolUse,
            tool,
            cmd_head,
            "allow",
            None,
            started,
        );
        return HookOutput::allow();
    }

    let budget_ms = policy.post_tool.timeout_ms.max(100);
    let deadline = started + Duration::from_millis(budget_ms);

    let candidate_paths = input.candidate_paths();

    // 1. Optional targeted formatting (fail-open, strictly bounded by remaining budget).
    if policy.post_tool.run_targeted_formatter {
        let is_shell = tool.as_deref().map(is_shell_tool_name).unwrap_or(false);
        if !is_shell {
            run_targeted_formatters(&candidate_paths, &input.cwd, deadline);
        }
    }

    // 2. Collect newly added lines from git diff and/or stdin edited content.
    let mut added_lines = Vec::new();
    if Instant::now() < deadline {
        collect_git_added_lines(
            &git_ctx,
            &input.cwd,
            &candidate_paths,
            deadline,
            &mut added_lines,
        );
    }
    if let Some(edited) = input.edited_content() {
        let source = candidate_paths
            .first()
            .cloned()
            .unwrap_or_else(|| "edited_content".to_string());
        collect_edited_added_lines(&source, &edited, &mut added_lines);
    }

    // 3. Scan added lines against rule_beating.patterns.
    let hits = detect_rule_beating(&added_lines, &policy.rule_beating.patterns);

    if let Some(first_hit) = hits.first() {
        let patterns_summary: Vec<String> = hits
            .iter()
            .take(5)
            .map(|h| format!("'{}' in {}", h.pattern, h.source))
            .collect();
        let detail = redact::redact_text(&patterns_summary.join("; "), &policy.secrets.regexes);
        let reason = format!(
            "Rule Beating suppression detected ({detail}). Fix the root cause instead of adding lint/type/compiler suppression directives."
        );
        let stderr_msg = format!("codex-harness [PostToolUse] rule beating detected: {detail}");
        let reason_code = format!("RULE_BEATING:{}", first_hit.pattern);

        record_telemetry(
            codex_home,
            &policy,
            &git_ctx,
            input,
            HookEvent::PostToolUse,
            tool,
            cmd_head,
            "block",
            Some(reason_code),
            started,
        );

        return HookOutput::json_stdout(
            json!({
                "decision": "block",
                "reason": reason,
            }),
            Some(stderr_msg),
        );
    }

    record_telemetry(
        codex_home,
        &policy,
        &git_ctx,
        input,
        HookEvent::PostToolUse,
        tool,
        cmd_head,
        "allow",
        None,
        started,
    );

    HookOutput::allow()
}

fn detect_rule_beating(
    added_lines: &[(String, String)],
    patterns: &[String],
) -> Vec<RuleBeatingHit> {
    let mut hits = Vec::new();
    let mut seen = HashSet::new();

    for (source, line) in added_lines {
        for pat in patterns {
            if pat.is_empty() || !line.contains(pat.as_str()) {
                continue;
            }
            let key = (pat, source);
            if seen.insert(key) {
                hits.push(RuleBeatingHit {
                    source: Path::new(source)
                        .file_name()
                        .and_then(|p| p.to_str())
                        .unwrap_or("edited file")
                        .to_string(),
                    pattern: pat.clone(),
                });
            }
        }
    }

    hits
}

fn collect_git_added_lines(
    git_ctx: &GitContext,
    cwd: &Path,
    candidate_paths: &[String],
    deadline: Instant,
    out: &mut Vec<(String, String)>,
) {
    let Some(ref repo_root) = git_ctx.repo_root else {
        return;
    };

    let has_head = Command::new("git")
        .arg("-C")
        .arg(repo_root)
        .args(["rev-parse", "--verify", "HEAD"])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .map(|s| s.success())
        .unwrap_or(false);

    if candidate_paths.is_empty() {
        let mut args = vec!["diff", "-U0", "--no-color"];
        if has_head {
            args.push("HEAD");
        }
        if let Some(diff_text) = run_git_with_deadline(repo_root, &args, deadline) {
            parse_unified_diff_added_lines("git-diff", &diff_text, out);
        }
        if !has_head {
            if let Some(cached) = run_git_with_deadline(
                repo_root,
                &["diff", "-U0", "--no-color", "--cached"],
                deadline,
            ) {
                parse_unified_diff_added_lines("git-diff-cached", &cached, out);
            }
        }
        return;
    }

    for raw_path in candidate_paths {
        if Instant::now() >= deadline {
            break;
        }
        let abs_path = resolve_candidate_path(cwd, raw_path);
        let rel_arg = abs_path
            .strip_prefix(repo_root)
            .unwrap_or(&abs_path)
            .to_string_lossy()
            .to_string();

        let mut args = vec!["diff", "-U0", "--no-color"];
        if has_head {
            args.push("HEAD");
        }
        args.push("--");
        args.push(&rel_arg);

        let mut got_diff = false;
        if let Some(diff_text) = run_git_with_deadline(repo_root, &args, deadline) {
            if !diff_text.trim().is_empty() {
                parse_unified_diff_added_lines(raw_path, &diff_text, out);
                got_diff = true;
            }
        }

        if !has_head {
            let cached_args = ["diff", "-U0", "--no-color", "--cached", "--", &rel_arg];
            if let Some(diff_text) = run_git_with_deadline(repo_root, &cached_args, deadline) {
                if !diff_text.trim().is_empty() {
                    parse_unified_diff_added_lines(raw_path, &diff_text, out);
                    got_diff = true;
                }
            }
        }

        // If the file is newly created (untracked), inspect its content directly.
        if !got_diff && abs_path.is_file() {
            let is_tracked = Command::new("git")
                .arg("-C")
                .arg(repo_root)
                .args(["ls-files", "--error-unmatch", "--", &rel_arg])
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .status()
                .map(|s| s.success())
                .unwrap_or(false);

            if !is_tracked {
                if let Ok(meta) = fs::metadata(&abs_path) {
                    if meta.len() <= 256 * 1024 {
                        if let Ok(content) = fs::read_to_string(&abs_path) {
                            for line in content.lines() {
                                out.push((raw_path.clone(), line.to_string()));
                            }
                        }
                    }
                }
            }
        }
    }
}

fn collect_edited_added_lines(source: &str, edited: &str, out: &mut Vec<(String, String)>) {
    let looks_like_diff = edited.contains("\n+++ ")
        || edited.starts_with("+++ ")
        || edited.contains("\n@@ ")
        || edited.starts_with("@@ ")
        || edited.contains("*** Update File:")
        || edited.contains("*** Add File:");

    if looks_like_diff {
        parse_unified_diff_added_lines(source, edited, out);
    } else {
        for line in edited.lines() {
            out.push((source.to_string(), line.to_string()));
        }
    }
}

fn parse_unified_diff_added_lines(
    default_source: &str,
    diff_text: &str,
    out: &mut Vec<(String, String)>,
) {
    let mut current_source = default_source.to_string();
    for line in diff_text.lines() {
        if let Some(rest) = line.strip_prefix("+++ b/") {
            let trimmed = rest.trim();
            if !trimmed.is_empty() && trimmed != "/dev/null" {
                current_source = trimmed.to_string();
            }
            continue;
        }
        if let Some(rest) = line.strip_prefix("*** Update File: ") {
            current_source = rest.trim().to_string();
            continue;
        }
        if let Some(rest) = line.strip_prefix("*** Add File: ") {
            current_source = rest.trim().to_string();
            continue;
        }
        if line.starts_with("+++ ") {
            continue;
        }
        if let Some(added) = line.strip_prefix('+') {
            out.push((current_source.clone(), added.to_string()));
        }
    }
}

fn run_targeted_formatters(paths: &[String], cwd: &Path, deadline: Instant) {
    for raw in paths {
        let now = Instant::now();
        if now + Duration::from_millis(120) >= deadline {
            break;
        }
        let abs = resolve_candidate_path(cwd, raw);
        if !abs.is_file() {
            continue;
        }
        let Some(ext) = abs.extension().and_then(|e| e.to_str()) else {
            continue;
        };
        let remaining = deadline
            .saturating_duration_since(now)
            .min(Duration::from_millis(350));
        match ext {
            "rs" => {
                if let Some(bin) = find_in_path("rustfmt") {
                    let mut cmd = Command::new(bin);
                    cmd.args(["--edition", "2021"]).arg(&abs);
                    let _ = run_silent_with_timeout(cmd, remaining);
                }
            }
            "go" => {
                if let Some(bin) = find_in_path("gofmt") {
                    let mut cmd = Command::new(bin);
                    cmd.arg("-w").arg(&abs);
                    let _ = run_silent_with_timeout(cmd, remaining);
                }
            }
            "py" => {
                if let Some(bin) = find_in_path("ruff") {
                    let mut cmd = Command::new(bin);
                    cmd.arg("format").arg(&abs);
                    let _ = run_silent_with_timeout(cmd, remaining);
                }
            }
            _ => {}
        }
    }
}

fn resolve_candidate_path(cwd: &Path, raw: &str) -> PathBuf {
    let p = Path::new(raw);
    if p.is_absolute() {
        p.to_path_buf()
    } else {
        cwd.join(p)
    }
}

fn run_git_with_deadline(repo_root: &Path, args: &[&str], deadline: Instant) -> Option<String> {
    let now = Instant::now();
    if now >= deadline {
        return None;
    }
    let timeout = deadline.saturating_duration_since(now);
    let mut cmd = Command::new("git");
    cmd.arg("-C")
        .arg(repo_root)
        .args(args)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());

    let mut child = cmd.spawn().ok()?;
    let stdout_pipe = child.stdout.take()?;
    let reader = thread::spawn(move || {
        let mut buf = Vec::new();
        let _ = std::io::Read::read_to_end(&mut std::io::BufReader::new(stdout_pipe), &mut buf);
        buf
    });

    loop {
        match child.try_wait() {
            Ok(Some(status)) => {
                let bytes = reader.join().unwrap_or_default();
                if status.success() {
                    return Some(String::from_utf8_lossy(&bytes).into_owned());
                }
                return None;
            }
            Ok(None) => {
                if Instant::now() >= deadline {
                    let _ = child.kill();
                    let _ = child.wait();
                    let _ = reader.join();
                    return None;
                }
                thread::sleep(Duration::from_millis(10).min(timeout));
            }
            Err(_) => {
                let _ = reader.join();
                return None;
            }
        }
    }
}

fn run_silent_with_timeout(mut cmd: Command, timeout: Duration) -> bool {
    cmd.stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    let Ok(mut child) = cmd.spawn() else {
        return false;
    };
    let deadline = Instant::now() + timeout;
    loop {
        match child.try_wait() {
            Ok(Some(status)) => return status.success(),
            Ok(None) => {
                if Instant::now() >= deadline {
                    let _ = child.kill();
                    let _ = child.wait();
                    return false;
                }
                thread::sleep(Duration::from_millis(15));
            }
            Err(_) => return false,
        }
    }
}

fn find_in_path(name: &str) -> Option<PathBuf> {
    let path_var = std::env::var_os("PATH")?;
    for dir in std::env::split_paths(&path_var) {
        let candidate = dir.join(name);
        if candidate.is_file() {
            return Some(candidate);
        }
    }
    None
}

fn is_readonly_tool_name(name: &str) -> bool {
    let lower = name.to_ascii_lowercase();
    matches!(
        lower.as_str(),
        "read"
            | "read_file"
            | "view_file"
            | "view_file_outline"
            | "view_code_item"
            | "grep"
            | "grep_search"
            | "glob"
            | "find_by_name"
            | "list_dir"
            | "ls"
    )
}
