pub mod permission;
pub mod post_tool;
pub mod pre_tool;
pub mod prompt;
pub mod session;
pub mod stop;
pub mod target;
pub(crate) mod verify;

use crate::cli::HookEvent;
use crate::policy::{
    FollowupStancePolicy, GitGuardPolicy, Policy, PostToolPolicy, ProtectedPathsPolicy,
    RuleBeatingPolicy, SecretsPolicy, StopGatePolicy, StopGuardPolicy,
};
use crate::telemetry::{self, TelemetryEvent};
use chrono::Utc;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::Instant;

#[cfg(unix)]
use std::os::unix::fs::OpenOptionsExt;

/// Structured outcome produced by running a hook handler.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HookOutput {
    pub exit_code: i32,
    pub stdout: Option<String>,
    pub stderr: Option<String>,
}

impl HookOutput {
    pub fn allow() -> Self {
        Self {
            exit_code: 0,
            stdout: None,
            stderr: None,
        }
    }

    pub fn allow_with_stderr(msg: impl Into<String>) -> Self {
        Self {
            exit_code: 0,
            stdout: None,
            stderr: Some(msg.into()),
        }
    }

    pub fn block_exit2(reason: impl Into<String>) -> Self {
        Self {
            exit_code: 2,
            stdout: None,
            stderr: Some(reason.into()),
        }
    }

    pub fn json_stdout(json: Value, stderr: Option<String>) -> Self {
        Self {
            exit_code: 0,
            stdout: Some(json.to_string()),
            stderr,
        }
    }
}

/// Entrypoint called from `main.rs` for `codex-harness hook <event>`.
pub fn run_hook(event: HookEvent, codex_home: &Path) -> i32 {
    let mut raw = String::new();
    if let Err(e) = std::io::stdin().read_to_string(&mut raw) {
        let msg = format!(
            "codex-harness [{}]: failed to read stdin: {e}",
            event.as_str()
        );
        eprintln!("{msg}");
        return match event {
            HookEvent::PreToolUse | HookEvent::UserPromptSubmit => 2,
            _ => 0,
        };
    }

    let out = run_hook_with_input(event, codex_home, &raw);
    if let Some(stdout) = out.stdout {
        println!("{stdout}");
    }
    if let Some(stderr) = out.stderr {
        eprintln!("{stderr}");
    }
    out.exit_code
}

/// Dispatch a hook event against a raw JSON stdin string (used by CLI and tests).
pub fn run_hook_with_input(event: HookEvent, codex_home: &Path, raw_stdin: &str) -> HookOutput {
    let started = Instant::now();
    let input = match HookInput::parse(raw_stdin) {
        Ok(parsed) => parsed,
        Err(err) => {
            return match event {
                HookEvent::PreToolUse | HookEvent::UserPromptSubmit => {
                    HookOutput::block_exit2(format!(
                        "codex-harness [{}] blocked: invalid hook JSON payload ({err}).",
                        event.as_str()
                    ))
                }
                _ => HookOutput::allow_with_stderr(format!(
                    "codex-harness [{}] warning: invalid hook JSON payload ({err}); ignoring.",
                    event.as_str()
                )),
            };
        }
    };

    match event {
        HookEvent::SessionStart => session::handle_start(&input, codex_home, started),
        HookEvent::SessionEnd => session::handle_end(&input, codex_home, started),
        HookEvent::UserPromptSubmit => prompt::handle(&input, codex_home, started),
        HookEvent::PreToolUse => pre_tool::handle(&input, codex_home, started),
        HookEvent::PermissionRequest => permission::handle(&input, codex_home, started),
        HookEvent::PostToolUse => post_tool::handle(&input, codex_home, started),
        HookEvent::Stop => stop::handle(&input, codex_home, started),
    }
}

/// Defensive wrapper around arbitrary Codex CLI hook stdin JSON payloads.
#[derive(Debug, Clone)]
pub struct HookInput {
    pub raw: Value,
    pub session_id: String,
    pub cwd: PathBuf,
}

impl HookInput {
    pub fn parse(raw_str: &str) -> Result<Self, String> {
        let trimmed = raw_str.trim();
        let raw: Value = if trimmed.is_empty() {
            Value::Object(Default::default())
        } else {
            serde_json::from_str(trimmed).map_err(|e| e.to_string())?
        };

        let session_id = first_string(
            &raw,
            &[
                "session_id",
                "sessionId",
                "thread_id",
                "threadId",
                "conversation_id",
                "id",
            ],
        )
        .unwrap_or_else(|| "unknown-session".to_string());

        let cwd = first_string(
            &raw,
            &[
                "cwd",
                "working_directory",
                "workdir",
                "workspace",
                "root",
                "repo_root",
            ],
        )
        .map(PathBuf::from)
        .unwrap_or_else(|| std::env::current_dir().unwrap_or_else(|_| PathBuf::from(".")));

        Ok(Self {
            raw,
            session_id,
            cwd,
        })
    }

    pub fn tool_name(&self) -> Option<String> {
        if let Some(s) = first_string(
            &self.raw,
            &["tool_name", "toolName", "recipient_name", "name"],
        ) {
            return Some(s);
        }
        match self.raw.get("tool") {
            Some(Value::String(s)) if !s.trim().is_empty() => Some(s.trim().to_string()),
            Some(Value::Object(map)) => map
                .get("name")
                .or_else(|| map.get("tool_name"))
                .and_then(|v| v.as_str())
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty()),
            _ => None,
        }
    }

    /// Return the parsed `tool_input` / `input` / `arguments` object if available.
    pub fn tool_input_value(&self) -> Option<Value> {
        for key in [
            "tool_input",
            "input",
            "arguments",
            "args",
            "params",
            "parameters",
        ] {
            if let Some(val) = self.raw.get(key) {
                match val {
                    Value::String(s) => {
                        let t = s.trim();
                        if t.starts_with('{') {
                            if let Ok(parsed) = serde_json::from_str::<Value>(t) {
                                return Some(parsed);
                            }
                        }
                        return Some(Value::String(s.clone()));
                    }
                    Value::Null => continue,
                    other => return Some(other.clone()),
                }
            }
        }
        None
    }

    /// Extract shell command string from common Codex/Claude tool payload variants.
    pub fn command(&self) -> Option<String> {
        if let Some(cmd) = first_string(&self.raw, &["command", "cmd", "shell_command", "script"]) {
            return Some(cmd);
        }
        let ti = self.tool_input_value()?;
        match &ti {
            Value::String(s) if !s.trim().is_empty() => {
                // Only treat plain string `input` as a shell command when tool is shell-like
                // or no file path key is present.
                let is_shell_tool = self
                    .tool_name()
                    .map(|t| is_shell_tool_name(&t))
                    .unwrap_or(true);
                if is_shell_tool {
                    Some(s.clone())
                } else {
                    None
                }
            }
            Value::Object(_) => {
                if let Some(cmd) =
                    first_string(&ti, &["command", "cmd", "shell_command", "script", "bash"])
                {
                    return Some(cmd);
                }
                for array_key in ["argv", "args", "command"] {
                    if let Some(Value::Array(arr)) = ti.get(array_key) {
                        let parts: Vec<String> = arr
                            .iter()
                            .filter_map(|v| v.as_str().map(ToString::to_string))
                            .collect();
                        if !parts.is_empty() {
                            return Some(parts.join(" "));
                        }
                    }
                }
                None
            }
            _ => None,
        }
    }

    pub fn command_head(&self) -> Option<String> {
        let command = self.command()?;
        match command.split_whitespace().next()? {
            tool @ ("git" | "gh" | "cargo" | "npm" | "rg" | "fd" | "jq" | "go" | "python3") => {
                Some(tool.to_string())
            }
            _ => None,
        }
    }

    /// Extract candidate file paths referenced directly by file tools or patch payloads.
    pub fn candidate_paths(&self) -> Vec<String> {
        let mut out = Vec::new();
        let path_keys = [
            "file_path",
            "path",
            "target_file",
            "target_path",
            "filename",
            "file",
            "AbsolutePath",
            "TargetFile",
            "destination",
            "source",
        ];

        collect_paths_from_value(&self.raw, &path_keys, &mut out);
        if let Some(ti) = self.tool_input_value() {
            collect_paths_from_value(&ti, &path_keys, &mut out);
            if let Some(patch) = first_string(&ti, &["patch", "diff", "input"]) {
                extract_patch_paths(&patch, &mut out);
            }
            if self
                .tool_name()
                .is_some_and(|name| name.eq_ignore_ascii_case("apply_patch"))
            {
                // A patch may arrive verbatim or in the command field of a tool call.
                if let Some(patch) = ti.as_str().or_else(|| ti.get("command")?.as_str()) {
                    extract_patch_paths(patch, &mut out);
                }
            }
        }
        if let Some(patch) = first_string(&self.raw, &["patch", "diff"]) {
            extract_patch_paths(&patch, &mut out);
        }

        dedup_preserve_order(out)
    }

    /// Extract user prompt text for `UserPromptSubmit`.
    pub fn prompt_text(&self) -> Option<String> {
        if let Some(s) = first_string(
            &self.raw,
            &[
                "prompt",
                "user_prompt",
                "message",
                "text",
                "content",
                "input",
            ],
        ) {
            return Some(s);
        }
        if let Some(Value::Object(msg)) = self.raw.get("message") {
            if let Some(s) = msg.get("content").and_then(|v| v.as_str()) {
                return Some(s.to_string());
            }
            if let Some(Value::Array(parts)) = msg.get("content") {
                let joined: Vec<&str> = parts
                    .iter()
                    .filter_map(|p| p.get("text").and_then(|t| t.as_str()))
                    .collect();
                if !joined.is_empty() {
                    return Some(joined.join("\n"));
                }
            }
        }
        None
    }

    /// Extract edited/written content or patch text for `PostToolUse`.
    pub fn edited_content(&self) -> Option<String> {
        let mut chunks = Vec::new();
        if let Some(ti) = self.tool_input_value() {
            for key in [
                "patch",
                "diff",
                "new_string",
                "new_str",
                "replacement",
                "content",
                "text",
                "ReplacementContent",
                "CodeContent",
            ] {
                if let Some(s) = ti.get(key).and_then(|v| v.as_str()) {
                    if !s.is_empty() {
                        chunks.push(s.to_string());
                    }
                }
            }
            if let Some(Value::Array(edits)) = ti.get("ReplacementChunks") {
                for chunk in edits {
                    if let Some(s) = chunk.get("ReplacementContent").and_then(|v| v.as_str()) {
                        chunks.push(s.to_string());
                    }
                }
            }
        }
        for key in ["patch", "diff", "content", "new_string"] {
            if let Some(s) = self.raw.get(key).and_then(|v| v.as_str()) {
                if !s.is_empty() {
                    chunks.push(s.to_string());
                }
            }
        }
        if chunks.is_empty() {
            None
        } else {
            Some(chunks.join("\n"))
        }
    }

    /// Keep arbitrary command arguments, paths and messages off the lock screen.
    pub fn permission_summary(&self) -> String {
        "Review the request in Codex.".into()
    }

    pub fn transcript_path(&self) -> Option<PathBuf> {
        first_string(&self.raw, &["transcript_path", "transcriptPath"]).map(PathBuf::from)
    }

    pub fn stop_hook_active(&self) -> bool {
        for key in ["stop_hook_active", "stopHookActive"] {
            if let Some(val) = self.raw.get(key) {
                match val {
                    Value::Bool(b) => return *b,
                    Value::String(s) => {
                        let lower = s.trim().to_ascii_lowercase();
                        if matches!(lower.as_str(), "true" | "1" | "yes") {
                            return true;
                        }
                    }
                    Value::Number(n) if n.as_i64().unwrap_or(0) != 0 => return true,
                    _ => {}
                }
            }
        }
        false
    }

    /// Resolve a shell tool's workdir without changing the session's verification root.
    fn tool_cwd(&self) -> PathBuf {
        if self
            .tool_name()
            .is_some_and(|name| !is_shell_tool_name(&name))
        {
            return self.cwd.clone();
        }
        self.tool_input_value()
            .as_ref()
            .and_then(|args| args.get("workdir"))
            .and_then(Value::as_str)
            .filter(|dir| !dir.is_empty())
            .map_or_else(|| self.cwd.clone(), |dir| self.cwd.join(dir))
    }
}

pub fn is_shell_tool_name(name: &str) -> bool {
    let lower = name.to_ascii_lowercase();
    matches!(
        lower.as_str(),
        "bash" | "shell" | "sh" | "exec_command" | "run_command" | "terminal" | "local_shell"
    ) || lower.contains("shell")
        || lower.contains("bash")
        || lower.contains("command")
}

fn first_string(val: &Value, keys: &[&str]) -> Option<String> {
    let obj = val.as_object()?;
    for key in keys {
        if let Some(Value::String(s)) = obj.get(*key) {
            let trimmed = s.trim();
            if !trimmed.is_empty() {
                return Some(trimmed.to_string());
            }
        }
    }
    None
}

fn collect_paths_from_value(val: &Value, keys: &[&str], out: &mut Vec<String>) {
    let Some(obj) = val.as_object() else {
        return;
    };
    for key in keys {
        if let Some(Value::String(s)) = obj.get(*key) {
            let t = s.trim();
            if !t.is_empty() {
                out.push(t.to_string());
            }
        }
    }
    for arr_key in ["paths", "files", "target_files"] {
        if let Some(Value::Array(items)) = obj.get(arr_key) {
            for item in items {
                if let Some(s) = item.as_str() {
                    let t = s.trim();
                    if !t.is_empty() {
                        out.push(t.to_string());
                    }
                }
            }
        }
    }
}

fn extract_patch_paths(patch: &str, out: &mut Vec<String>) {
    for line in patch.lines() {
        let trimmed = line.trim();
        for prefix in [
            "*** Update File: ",
            "*** Add File: ",
            "*** Delete File: ",
            "*** Move to: ",
            "+++ b/",
            "--- a/",
        ] {
            if let Some(rest) = trimmed.strip_prefix(prefix) {
                let p = rest.trim();
                if !p.is_empty() && p != "/dev/null" {
                    out.push(p.to_string());
                }
            }
        }
    }
}

fn dedup_preserve_order(items: Vec<String>) -> Vec<String> {
    let mut seen = std::collections::HashSet::new();
    let mut out = Vec::with_capacity(items.len());
    for item in items {
        if seen.insert(item.clone()) {
            out.push(item);
        }
    }
    out
}

/// Snapshot of Git repository context for the current working directory.
#[derive(Debug, Clone)]
pub struct GitContext {
    pub repo_root: Option<PathBuf>,
    pub repo_name: String,
    pub branch: String,
    pub is_worktree: bool,
    pub has_verify_script: bool,
}

impl GitContext {
    pub fn inspect(cwd: &Path) -> Self {
        let mut git = Self::for_tool(cwd);
        git.has_verify_script =
            matches!(target::Target::resolve(cwd, &git), Ok(Some(t)) if t.script().is_file());
        git
    }

    // Ordinary tool events only need Git metadata. Do not traverse nested repositories here.
    fn for_tool(cwd: &Path) -> Self {
        let repo_root = run_git(cwd, &["rev-parse", "--show-toplevel"]).map(PathBuf::from);
        let fallback_name = cwd
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("unknown")
            .to_string();

        let Some(ref root) = repo_root else {
            return Self {
                repo_root: None,
                repo_name: fallback_name,
                branch: "unknown".to_string(),
                is_worktree: false,
                has_verify_script: false,
            };
        };

        let repo_name = root
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or(&fallback_name)
            .to_string();

        let branch = local_branch(root).unwrap_or_else(|| "detached".to_string());

        let is_worktree = detect_is_worktree(root);

        Self {
            repo_root,
            repo_name,
            branch,
            is_worktree,
            has_verify_script: false,
        }
    }

    /// Compatibility query for callers requiring a bool. Unknown is never clean.
    pub fn is_dirty(&self) -> bool {
        self.repo_root.as_ref().is_some_and(|repo| {
            target::RepoStatus::read(repo).is_none_or(|s| !s.entries.is_empty())
        })
    }
}

fn detect_is_worktree(repo_root: &Path) -> bool {
    if repo_root.join(".git").is_file() {
        return true;
    }
    let git_dir = run_git(repo_root, &["rev-parse", "--git-dir"]);
    let common_dir = run_git(repo_root, &["rev-parse", "--git-common-dir"]);
    match (git_dir, common_dir) {
        (Some(gd), Some(cd)) => {
            let p1 = fs::canonicalize(repo_root.join(&gd)).unwrap_or_else(|_| PathBuf::from(gd));
            let p2 = fs::canonicalize(repo_root.join(&cd)).unwrap_or_else(|_| PathBuf::from(cd));
            p1 != p2
        }
        _ => false,
    }
}

pub(super) const GIT_CONTEXT: &[&str] = &[
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
];

fn git_command(cwd: &Path) -> Option<Command> {
    let mut cmd = Command::new(crate::validate::external_executable("git", cwd)?);
    for key in GIT_CONTEXT {
        cmd.env_remove(key);
    }
    cmd.envs([("GIT_TERMINAL_PROMPT", "0"), ("GIT_OPTIONAL_LOCKS", "0")])
        .arg("-C")
        .arg(cwd);
    Some(cmd)
}

fn local_branch(cwd: &Path) -> Option<String> {
    let reference = run_git(cwd, &["symbolic-ref", "--quiet", "HEAD"])?;
    let branch = reference.strip_prefix("refs/heads/")?;
    (!branch.is_empty() && !branch.contains(char::is_whitespace)).then(|| branch.to_string())
}

pub fn run_git(cwd: &Path, args: &[&str]) -> Option<String> {
    let raw = verify::capture(
        git_command(cwd)?.args(args),
        std::time::Duration::from_millis(700),
        16384,
    )?;
    let output = String::from_utf8(raw).ok()?;
    let line = output.strip_suffix('\n').unwrap_or(&output);
    (!line.is_empty() && !line.contains(['\n', '\r', '\0'])).then(|| line.to_string())
}

/// Persistent per-session runtime state stored at `<codex_home>/state/<session_id>.json`.
#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct SessionState {
    pub session_id: String,
    pub started_at: String,
    #[serde(default)]
    pub last_updated_at: String,
    #[serde(default)]
    pub repo: String,
    #[serde(default)]
    pub branch: String,
    #[serde(default)]
    pub is_worktree: bool,
    #[serde(default)]
    pub has_verify_script: bool,
    #[serde(default)]
    pub stop_blocks: u32,
    #[serde(default)]
    pub prompt_turns: u32,
    #[serde(default)]
    pub last_verify_error: Option<String>,
}

impl SessionState {
    fn new(input: &HookInput, git: &GitContext, has_verify_script: bool) -> Self {
        let now = Utc::now().to_rfc3339();
        Self {
            session_id: input.session_id.clone(),
            started_at: now.clone(),
            last_updated_at: now,
            repo: git.repo_name.clone(),
            branch: git.branch.clone(),
            is_worktree: git.is_worktree,
            has_verify_script,
            ..Self::default()
        }
    }

    fn load_or_init(home: &Path, input: &HookInput, git: &GitContext) -> Self {
        Self::load(home, &input.session_id).unwrap_or_else(|| {
            let has_script = matches!(target::Target::resolve(&input.cwd, git), Ok(Some(t)) if t.script().is_file());
            Self::new(input, git, has_script)
        })
    }

    pub fn state_path(codex_home: &Path, session_id: &str) -> PathBuf {
        let safe = sanitize_session_id(session_id);
        codex_home.join("state").join(format!("{safe}.json"))
    }

    pub fn load(codex_home: &Path, session_id: &str) -> Option<Self> {
        let path = Self::state_path(codex_home, session_id);
        if codex_home.join("state").is_symlink() || !crate::regular_or_absent(&path) {
            return None;
        }
        let raw = fs::read_to_string(path).ok()?;
        serde_json::from_str(&raw).ok()
    }

    pub fn save(&self, codex_home: &Path) -> Result<(), String> {
        use std::io::Write;
        let dir = crate::runtime_dir(codex_home, "state")?;
        let path = Self::state_path(codex_home, &self.session_id);
        if !crate::regular_or_absent(&path) {
            return Err("check the session state file type and links".into());
        }
        let content = serde_json::to_vec_pretty(self).map_err(|e| e.to_string())?;
        // Readers only observe complete snapshots, including during concurrent hook calls.
        let staged = dir.join(format!(
            ".session-{}-{}",
            std::process::id(),
            Utc::now().timestamp_micros()
        ));
        let mut options = fs::OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        options.mode(0o600);
        let mut file = options.open(&staged).map_err(|e| e.to_string())?;
        if let Err(e) = file
            .write_all(&content)
            .and_then(|_| fs::rename(&staged, &path))
        {
            let _ = fs::remove_file(staged);
            return Err(format!("cannot save session state: {e}"));
        }
        Ok(())
    }

    pub fn remove(codex_home: &Path, session_id: &str) {
        let path = Self::state_path(codex_home, session_id);
        if !codex_home.join("state").is_symlink() && crate::regular_or_absent(&path) {
            let _ = fs::remove_file(path);
        }
    }
}

pub fn sanitize_session_id(session_id: &str) -> String {
    let mut cleaned: String = session_id
        .chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || c == '-' || c == '_' {
                c
            } else {
                '_'
            }
        })
        .collect();
    if cleaned.is_empty() {
        cleaned = "unknown-session".to_string();
    }
    cleaned.truncate(96);
    cleaned
}

/// Fallback policy used solely for telemetry redaction when `Policy::load` fails.
pub fn fallback_redaction_policy() -> Policy {
    Policy {
        version: 1,
        stop_gate: StopGatePolicy {
            max_blocks_per_turn: 3,
            verify_timeout_secs: 120,
            require_git_dirty_to_verify: true,
        },
        post_tool: PostToolPolicy {
            timeout_ms: 800,
            run_targeted_formatter: false,
        },
        protected_paths: ProtectedPathsPolicy {
            blocked_globs: Vec::new(),
        },
        git_guard: GitGuardPolicy {
            protected_branches: vec![
                "main".to_string(),
                "master".to_string(),
                "production".to_string(),
            ],
            forbid_commit_on_protected_branch: true,
            forbid_add_all: true,
            forbid_no_verify: true,
        },
        rule_beating: RuleBeatingPolicy {
            patterns: Vec::new(),
        },
        secrets: SecretsPolicy {
            regexes: vec![
                "sk-[A-Za-z0-9]{20,}".to_string(),
                "ghp_[A-Za-z0-9]{30,}".to_string(),
                "github_pat_[A-Za-z0-9_]{20,}".to_string(),
                "AKIA[0-9A-Z]{16}".to_string(),
                "-----BEGIN (RSA|EC|OPENSSH|PRIVATE) KEY-----".to_string(),
            ],
        },
        followup_stance: FollowupStancePolicy::default(),
        stop_guard: StopGuardPolicy::default(),
    }
}

#[allow(clippy::too_many_arguments)]
pub fn record_telemetry(
    codex_home: &Path,
    policy: &Policy,
    git_ctx: &GitContext,
    input: &HookInput,
    event: HookEvent,
    tool: Option<String>,
    command_head: Option<String>,
    decision: &str,
    reason_code: Option<String>,
    started: Instant,
) {
    let ev = TelemetryEvent {
        verification: None,
        ts: Utc::now().to_rfc3339(),
        session_id: input.session_id.clone(),
        repo: target::id(&git_ctx.repo_root),
        branch: target::id(&git_ctx.branch),
        is_worktree: git_ctx.is_worktree,
        event: event.as_str().to_string(),
        tool,
        command_head,
        decision: decision.to_string(),
        reason_code,
        duration_ms: started.elapsed().as_millis() as u64,
    };
    if telemetry::append_for_role(codex_home, &ev, policy, session::role(input, codex_home))
        .is_err()
    {
        eprintln!("codex-harness warning: could not record hook telemetry");
    }
}
