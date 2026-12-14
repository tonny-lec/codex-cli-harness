use crate::cli::HookEvent;
use crate::hooks::{
    fallback_redaction_policy, record_telemetry, GitContext, HookInput, HookOutput,
};
use crate::policy::Policy;
use crate::redact;
use regex::Regex;
use std::path::Path;
use std::sync::OnceLock;
use std::time::Instant;

/// Handle `PreToolUse`: fail-closed if policy fails to load, and enforce protected paths,
/// git guards, and dangerous shell operator / command patterns.
pub fn handle(input: &HookInput, codex_home: &Path, started: Instant) -> HookOutput {
    let cwd = input.tool_cwd();
    let git_ctx = GitContext::for_tool(&cwd);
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
                HookEvent::PreToolUse,
                tool,
                cmd_head,
                "block",
                Some("POLICY_LOAD_FAILED".to_string()),
                started,
            );
            return HookOutput::block_exit2(format!(
                "codex-harness [PreToolUse] blocked: failed to load harness-policy.toml ({e}). Run `codex-harness doctor` to diagnose and repair."
            ));
        }
    };

    // 1. Direct file path inspection on file read/write/patch tools.
    for path in input.candidate_paths() {
        if policy.is_path_protected(&path) {
            let safe_path = redact::redact_text(&path, &policy.secrets.regexes);
            return block_and_log(
                codex_home,
                &policy,
                &git_ctx,
                input,
                tool,
                cmd_head,
                "PROTECTED_PATH",
                format!(
                    "codex-harness [PreToolUse] blocked: access to protected path '{safe_path}' is forbidden by [protected_paths]. Use safe templates (e.g. .env.example) instead."
                ),
                started,
            );
        }
    }

    // 2. Shell command inspection (protected path arguments, git guards, dangerous patterns).
    if let Some(cmd) = input.command() {
        if let Some((reason_code, message)) = inspect_command(&cmd, &cwd, &policy) {
            let safe_msg = redact::redact_text(&message, &policy.secrets.regexes);
            return block_and_log(
                codex_home,
                &policy,
                &git_ctx,
                input,
                tool,
                cmd_head,
                reason_code,
                safe_msg,
                started,
            );
        }
    }

    record_telemetry(
        codex_home,
        &policy,
        &git_ctx,
        input,
        HookEvent::PreToolUse,
        tool,
        cmd_head,
        "allow",
        None,
        started,
    );

    HookOutput::allow()
}

#[allow(clippy::too_many_arguments)]
fn block_and_log(
    codex_home: &Path,
    policy: &Policy,
    git_ctx: &GitContext,
    input: &HookInput,
    tool: Option<String>,
    cmd_head: Option<String>,
    reason_code: &str,
    message: String,
    started: Instant,
) -> HookOutput {
    record_telemetry(
        codex_home,
        policy,
        git_ctx,
        input,
        HookEvent::PreToolUse,
        tool,
        cmd_head,
        "block",
        Some(reason_code.to_string()),
        started,
    );
    HookOutput::block_exit2(message)
}

fn pipe_to_shell_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(
            r"(?i)\b(?:curl|wget)\b[^|;\n]*\|\s*(?:sudo\s+)?(?:sh|bash|zsh|dash|ksh|fish|python3?|perl|ruby|node)\b",
        )
        .unwrap()
    })
}

fn proc_sub_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"(?i)(?:\b(?:sh|bash|zsh|source)|\.)\s+<\(\s*(?:curl|wget)\b").unwrap()
    })
}

/// Reuse the loaded policy without replaying a synthetic Hook or writing a second event.
pub fn sol_guard(home: &Path) -> i32 {
    use std::io::Read;
    #[derive(serde::Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Input {
        paths: Vec<String>,
        text: String,
        checks: Vec<Vec<String>>,
    }
    let mut body = Vec::new();
    const LIMIT: usize = 8 * 1024 * 1024;
    let Ok(n) = std::io::stdin()
        .take(LIMIT as u64 + 1)
        .read_to_end(&mut body)
    else {
        return 2;
    };
    let (Ok(policy), Ok(input), Ok(root)) = (
        Policy::load(home),
        serde_json::from_slice::<Input>(&body),
        std::env::current_dir(),
    ) else {
        return 2;
    };
    let protected = policy.protected_path_matcher();
    if n > LIMIT
        || input.paths.iter().any(|p| protected(p))
        || crate::redact::find_secret_match(&input.text, &policy.secrets.regexes).is_some()
        || input.checks.iter().any(|args| {
            args.is_empty() || inspect_command(&args.join(" "), &root, &policy).is_some()
        })
    {
        return 2;
    }
    println!("{{\"allowed\":true}}");
    0
}

fn inspect_command(cmd: &str, cwd: &Path, policy: &Policy) -> Option<(&'static str, String)> {
    if pipe_to_shell_regex().is_match(cmd) {
        return Some((
            "DANGEROUS_PIPE_TO_SHELL",
            "codex-harness [PreToolUse] blocked: piping remote download directly into a shell/interpreter (`curl/wget ... | sh`) is forbidden. Download, inspect, and verify first.".to_string(),
        ));
    }

    if proc_sub_regex().is_match(cmd) {
        return Some((
            "DANGEROUS_PROCESS_SUBSTITUTION",
            "codex-harness [PreToolUse] blocked: executing remote content via process substitution (`bash <(curl ...)`) is forbidden.".to_string(),
        ));
    }

    // Collect all shell segments across top-level separators and nested `$(...)` / backticks.
    let mut segments = Vec::new();
    collect_command_segments(cmd, &mut segments);

    let protected = policy.protected_path_matcher();
    for tokens in segments {
        if tokens.is_empty() {
            continue;
        }

        // Check every token / redirection / assignment / inline script path against protected_paths.
        for token in &tokens {
            for candidate in extract_path_candidates_from_token(token) {
                if protected(&candidate) {
                    return Some((
                        "PROTECTED_PATH",
                        format!(
                            "codex-harness [PreToolUse] blocked: command references protected path '{candidate}' matching [protected_paths]. Use safe templates (e.g. .env.example) instead."
                        ),
                    ));
                }
            }
        }

        // Strip leading env assignments (`FOO=bar`) and transparent wrappers (`sudo`, `env`, etc.).
        let mut idx = 0;
        while idx < tokens.len() && is_env_assignment(&tokens[idx]) {
            idx += 1;
        }
        while idx < tokens.len() && is_transparent_wrapper(&tokens[idx]) {
            idx += 1;
            while idx < tokens.len() && is_env_assignment(&tokens[idx]) {
                idx += 1;
            }
        }
        if idx >= tokens.len() {
            continue;
        }

        let cmd_slice = &tokens[idx..];
        let head_name = Path::new(&cmd_slice[0])
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or(&cmd_slice[0]);

        if head_name == "eval" {
            return Some((
                "DANGEROUS_EVAL",
                "codex-harness [PreToolUse] blocked: `eval` execution is forbidden due to arbitrary code injection risk.".to_string(),
            ));
        }

        if head_name == "rm" && is_rm_rf(&cmd_slice[1..]) {
            return Some((
                "DANGEROUS_RM_RF",
                "codex-harness [PreToolUse] blocked: recursive forced deletion (`rm -rf`) is forbidden. Delete explicit non-recursive targets safely.".to_string(),
            ));
        }

        if head_name == "git" {
            let redirected = tokens[..idx]
                .iter()
                .filter_map(|s| s.split_once('='))
                .any(|(k, _)| k == "PATH" || super::GIT_CONTEXT.contains(&k));
            if let Some(hit) = inspect_git_command(&cmd_slice[1..], cwd, policy, redirected) {
                return Some(hit);
            }
        }
    }

    None
}

fn inspect_git_command(
    args: &[String],
    base_cwd: &Path,
    policy: &Policy,
    mut redirected: bool,
) -> Option<(&'static str, String)> {
    let mut effective_cwd = base_cwd.to_path_buf();
    let mut i = 0;
    let mut subcmd: Option<&str> = None;
    let mut subcmd_idx = args.len();

    while i < args.len() {
        let arg = args[i].as_str();
        redirected |= matches!(
            arg.split('=').next(),
            Some("--git-dir" | "--work-tree" | "--namespace" | "--bare")
        );
        if arg == "-C" {
            if let Some(dir) = args.get(i + 1) {
                effective_cwd.push(dir);
                i += 2;
                continue;
            }
        } else if let Some(dir) = arg.strip_prefix("-C") {
            if !dir.is_empty() {
                effective_cwd.push(dir);
                i += 1;
                continue;
            }
        } else if matches!(
            arg,
            "-c" | "--git-dir" | "--work-tree" | "--namespace" | "--super-prefix" | "--config-env"
        ) {
            i += 2;
            continue;
        } else if arg.starts_with('-') {
            i += 1;
            continue;
        } else {
            subcmd = Some(arg);
            subcmd_idx = i + 1;
            break;
        }
        i += 1;
    }

    let subcmd = subcmd?;
    let sub_args = &args[subcmd_idx..];

    if policy.git_guard.forbid_no_verify {
        let mut skip_next = false;
        for arg in sub_args {
            if skip_next {
                skip_next = false;
                continue;
            }
            if subcmd == "commit"
                && matches!(
                    arg.as_str(),
                    "-m" | "--message"
                        | "-F"
                        | "--file"
                        | "-C"
                        | "--reuse-message"
                        | "-c"
                        | "--reedit-message"
                )
            {
                skip_next = true;
                continue;
            }
            if arg == "--no-verify" || (subcmd == "commit" && short_flag_contains(arg, 'n')) {
                return Some((
                    "GIT_NO_VERIFY",
                    "codex-harness [PreToolUse] blocked: `--no-verify` is forbidden by [git_guard]. Allow git hooks to run or fix the underlying check.".to_string(),
                ));
            }
        }
    }

    if policy.git_guard.forbid_add_all && subcmd == "add" {
        for arg in sub_args {
            if arg == "-A"
                || arg == "--all"
                || arg == "."
                || arg == "./"
                || arg == ":/"
                || arg == "*"
                || short_flag_contains(arg, 'A')
            {
                return Some((
                    "GIT_ADD_ALL",
                    "codex-harness [PreToolUse] blocked: `git add -A` / `git add .` is forbidden by [git_guard]. Stage explicit file paths instead (`git add <file>`).".to_string(),
                ));
            }
        }
    }

    if policy.git_guard.forbid_commit_on_protected_branch && subcmd == "commit" {
        let redirect = redirected
            || super::GIT_CONTEXT
                .iter()
                .any(|key| std::env::var_os(key).is_some());
        let Some(branch) = super::local_branch(&effective_cwd).filter(|_| !redirect) else {
            return Some(("GIT_CONTEXT_UNKNOWN",
                "codex-harness [PreToolUse] blocked: cannot confirm the target branch. Check Git, the working directory, and the selected local branch.".to_string()));
        };
        if policy
            .git_guard
            .protected_branches
            .iter()
            .any(|b| b == &branch)
        {
            return Some((
                "PROTECTED_BRANCH_COMMIT",
                format!(
                    "codex-harness [PreToolUse] blocked: direct `git commit` on protected branch '{}' is forbidden by [git_guard]. Create a feature branch or worktree first (`git checkout -b feat/...`).",
                    branch
                ),
            ));
        }
    }

    None
}

fn short_flag_contains(arg: &str, needle: char) -> bool {
    arg.starts_with('-') && !arg.starts_with("--") && arg[1..].contains(needle)
}

fn is_rm_rf(args: &[String]) -> bool {
    let mut has_recursive = false;
    let mut has_force = false;
    for arg in args {
        if arg == "--" {
            break;
        }
        if arg == "--recursive" {
            has_recursive = true;
        } else if arg == "--force" {
            has_force = true;
        } else if arg.starts_with('-') && !arg.starts_with("--") {
            let flags = &arg[1..];
            if flags.contains('r') || flags.contains('R') {
                has_recursive = true;
            }
            if flags.contains('f') {
                has_force = true;
            }
        }
    }
    has_recursive && has_force
}

fn is_env_assignment(token: &str) -> bool {
    let Some((lhs, _)) = token.split_once('=') else {
        return false;
    };
    !lhs.is_empty()
        && !lhs.starts_with('-')
        && lhs.chars().all(|c| c.is_ascii_alphanumeric() || c == '_')
}

fn is_transparent_wrapper(token: &str) -> bool {
    let name = Path::new(token)
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or(token);
    matches!(name, "sudo" | "env" | "command" | "nohup" | "time")
}

fn extract_path_candidates_from_token(token: &str) -> Vec<String> {
    let mut candidates = Vec::new();
    let trimmed = token.trim_start_matches(['<', '>']);
    if !trimmed.is_empty() {
        candidates.push(trimmed.to_string());
    }
    if let Some((_, rhs)) = trimmed.split_once('=') {
        let rhs_clean = rhs.trim_matches(['\'', '"']);
        if !rhs_clean.is_empty() {
            candidates.push(rhs_clean.to_string());
        }
    }
    // Inspect inline script expressions (e.g. `open('.env')`) without breaking normal paths.
    if trimmed.contains('(') || trimmed.contains('\'') || trimmed.contains('"') {
        for part in trimmed.split(['(', ')', '\'', '"', ',', ';', ' ', '\t', '\n']) {
            let p = part.trim();
            if !p.is_empty() {
                candidates.push(p.to_string());
            }
        }
    }
    candidates
}

/// Split a shell command into command token vectors at `;`, `|`, `||`, `&&`, `\n`,
/// and recursively extract `$(...)` / backtick subshell commands.
fn collect_command_segments(cmd: &str, out: &mut Vec<Vec<String>>) {
    let chars: Vec<char> = cmd.chars().collect();
    let mut i = 0;
    let mut current_tokens: Vec<String> = Vec::new();
    let mut current_tok = String::new();
    let mut in_single = false;
    let mut in_double = false;

    let flush_tok = |tok: &mut String, tokens: &mut Vec<String>| {
        if !tok.is_empty() {
            tokens.push(std::mem::take(tok));
        }
    };
    let flush_seg = |tok: &mut String, tokens: &mut Vec<String>, out: &mut Vec<Vec<String>>| {
        flush_tok(tok, tokens);
        if !tokens.is_empty() {
            out.push(std::mem::take(tokens));
        }
    };

    while i < chars.len() {
        let c = chars[i];

        if in_single {
            if c == '\'' {
                in_single = false;
            } else {
                current_tok.push(c);
            }
            i += 1;
            continue;
        }

        if c == '\\' && i + 1 < chars.len() {
            current_tok.push(chars[i + 1]);
            i += 2;
            continue;
        }

        if in_double {
            if c == '"' {
                in_double = false;
                i += 1;
                continue;
            }
            if c == '$' && i + 1 < chars.len() && chars[i + 1] == '(' {
                let (inner, next_i) = extract_paren_subshell(&chars, i + 2);
                collect_command_segments(&inner, out);
                current_tok.push_str(&inner);
                i = next_i;
                continue;
            }
            if c == '`' {
                let (inner, next_i) = extract_backtick_subshell(&chars, i + 1);
                collect_command_segments(&inner, out);
                current_tok.push_str(&inner);
                i = next_i;
                continue;
            }
            current_tok.push(c);
            i += 1;
            continue;
        }

        // Unquoted context
        match c {
            '\'' => {
                in_single = true;
                i += 1;
            }
            '"' => {
                in_double = true;
                i += 1;
            }
            '$' if i + 1 < chars.len() && chars[i + 1] == '(' => {
                let (inner, next_i) = extract_paren_subshell(&chars, i + 2);
                collect_command_segments(&inner, out);
                current_tok.push_str(&inner);
                i = next_i;
            }
            '`' => {
                let (inner, next_i) = extract_backtick_subshell(&chars, i + 1);
                collect_command_segments(&inner, out);
                current_tok.push_str(&inner);
                i = next_i;
            }
            ';' | '\n' => {
                flush_seg(&mut current_tok, &mut current_tokens, out);
                i += 1;
            }
            '|' => {
                flush_seg(&mut current_tok, &mut current_tokens, out);
                if i + 1 < chars.len() && chars[i + 1] == '|' {
                    i += 2;
                } else {
                    i += 1;
                }
            }
            '&' => {
                flush_seg(&mut current_tok, &mut current_tokens, out);
                if i + 1 < chars.len() && chars[i + 1] == '&' {
                    i += 2;
                } else {
                    i += 1;
                }
            }
            '<' if i + 1 < chars.len() && chars[i + 1] == '(' => {
                let (inner, next_i) = extract_paren_subshell(&chars, i + 2);
                collect_command_segments(&inner, out);
                i = next_i;
            }
            c if c.is_whitespace() => {
                flush_tok(&mut current_tok, &mut current_tokens);
                i += 1;
            }
            _ => {
                current_tok.push(c);
                i += 1;
            }
        }
    }

    flush_seg(&mut current_tok, &mut current_tokens, out);
}

fn extract_paren_subshell(chars: &[char], start: usize) -> (String, usize) {
    let mut depth = 1usize;
    let mut i = start;
    let mut inner = String::new();
    while i < chars.len() {
        let c = chars[i];
        if c == '(' {
            depth += 1;
            inner.push(c);
        } else if c == ')' {
            depth -= 1;
            if depth == 0 {
                return (inner, i + 1);
            }
            inner.push(c);
        } else {
            inner.push(c);
        }
        i += 1;
    }
    (inner, i)
}

fn extract_backtick_subshell(chars: &[char], start: usize) -> (String, usize) {
    let mut i = start;
    let mut inner = String::new();
    while i < chars.len() {
        let c = chars[i];
        if c == '`' {
            return (inner, i + 1);
        }
        inner.push(c);
        i += 1;
    }
    (inner, i)
}
