use codex_harness::cli::HookEvent;
use codex_harness::hooks::{run_hook_with_input, SessionState};
use serde_json::Value;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use tempfile::TempDir;

#[cfg(unix)]
use std::os::unix::fs::PermissionsExt;

fn fixtures_dir() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("..")
        .join("tests")
        .join("fixtures")
}

fn load_fixture_with_cwd(name: &str, cwd: &Path) -> String {
    let raw = fs::read_to_string(fixtures_dir().join(name))
        .unwrap_or_else(|e| panic!("failed to read fixture {name}: {e}"));
    let mut val: Value = serde_json::from_str(&raw)
        .unwrap_or_else(|e| panic!("failed to parse fixture {name}: {e}"));
    if let Some(obj) = val.as_object_mut() {
        obj.insert(
            "cwd".to_string(),
            Value::String(cwd.to_string_lossy().into_owned()),
        );
    }
    val.to_string()
}

fn write_default_policy(codex_home: &Path) {
    let policy_src = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("..")
        .join("codex")
        .join("harness-policy.toml");
    let content = fs::read_to_string(&policy_src)
        .unwrap_or_else(|e| panic!("failed to read {}: {e}", policy_src.display()));
    fs::write(codex_home.join("harness-policy.toml"), content).unwrap();
}

fn init_git_repo(branch: &str) -> TempDir {
    let dir = TempDir::new().unwrap();
    let root = dir.path();

    run_git_ok(root, &["init", "-b", branch]);
    run_git_ok(root, &["config", "user.email", "test@example.com"]);
    run_git_ok(root, &["config", "user.name", "Harness Test"]);

    fs::write(root.join("README.md"), "# Test Repo\n").unwrap();
    run_git_ok(root, &["add", "README.md"]);
    run_git_ok(root, &["commit", "-m", "initial commit"]);
    dir
}

fn run_git_ok(cwd: &Path, args: &[&str]) {
    let out = Command::new("git")
        .arg("-C")
        .arg(cwd)
        .args(args)
        .output()
        .expect("git must run");
    assert!(
        out.status.success(),
        "git {:?} failed: stdout={}, stderr={}",
        args,
        String::from_utf8_lossy(&out.stdout),
        String::from_utf8_lossy(&out.stderr)
    );
}

fn install_verify_script(repo_root: &Path, body: &str) {
    let codex_dir = repo_root.join(".codex");
    fs::create_dir_all(&codex_dir).unwrap();
    let script = codex_dir.join("verify.sh");
    fs::write(&script, body).unwrap();
    #[cfg(unix)]
    {
        fs::set_permissions(&script, fs::Permissions::from_mode(0o755)).unwrap();
    }
}

fn read_all_telemetry(codex_home: &Path) -> String {
    let dir = codex_home.join("telemetry");
    if !dir.exists() {
        return String::new();
    }
    let mut combined = String::new();
    for entry in fs::read_dir(dir).unwrap().flatten() {
        if entry.path().is_file() {
            combined.push_str(&fs::read_to_string(entry.path()).unwrap());
        }
    }
    combined
}

#[test]
fn session_start_initializes_state_and_session_end_cleans_up() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());

    let repo = init_git_repo("feat/session-check");
    install_verify_script(repo.path(), "#!/usr/bin/env bash\nexit 0\n");

    let start_json = load_fixture_with_cwd("session_start.json", repo.path());
    let out_start = run_hook_with_input(HookEvent::SessionStart, codex_home.path(), &start_json);
    assert_eq!(out_start.exit_code, 0);

    let state = SessionState::load(codex_home.path(), "sess_test_01")
        .expect("session state file should exist after SessionStart");
    assert_eq!(state.branch, "feat/session-check");
    assert!(state.has_verify_script);
    assert_eq!(state.stop_blocks, 0);

    let end_json = load_fixture_with_cwd("session_end.json", repo.path());
    let out_end = run_hook_with_input(HookEvent::SessionEnd, codex_home.path(), &end_json);
    assert_eq!(out_end.exit_code, 0);
    assert!(
        SessionState::load(codex_home.path(), "sess_test_01").is_none(),
        "session state file should be cleaned up on SessionEnd"
    );

    let logs = read_all_telemetry(codex_home.path());
    assert!(logs.contains("\"event\":\"SessionStart\""));
    assert!(logs.contains("\"event\":\"SessionEnd\""));
}

#[test]
fn user_prompt_submit_fail_closed_on_missing_or_corrupt_policy() {
    let codex_home = TempDir::new().unwrap();
    let repo = TempDir::new().unwrap();
    let safe_json = load_fixture_with_cwd("user_prompt_safe.json", repo.path());

    let missing_out =
        run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &safe_json);
    assert_eq!(missing_out.exit_code, 2);
    assert!(missing_out
        .stderr
        .as_deref()
        .unwrap_or("")
        .contains("doctor"));

    fs::write(codex_home.path().join("harness-policy.toml"), "invalid = [").unwrap();
    let corrupt_out =
        run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &safe_json);
    assert_eq!(corrupt_out.exit_code, 2);
}

#[test]
fn user_prompt_submit_blocks_secret_and_allows_safe_prompt() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = TempDir::new().unwrap();

    let safe_json = load_fixture_with_cwd("user_prompt_safe.json", repo.path());
    let out_safe = run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &safe_json);
    assert_eq!(out_safe.exit_code, 0);

    let secret_json = load_fixture_with_cwd("user_prompt_secret.json", repo.path());
    let out_secret =
        run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &secret_json);
    assert_eq!(out_secret.exit_code, 2);
    let stderr = out_secret.stderr.unwrap_or_default();
    assert!(!stderr.contains("sk-AbCdEfGhIjKlMnOpQrStUvWx1234"));
    assert!(stderr.contains("[REDACTED]"));
}

#[test]
fn pre_tool_use_fail_closed_with_doctor_hint_on_bad_policy() {
    let codex_home = TempDir::new().unwrap();
    let repo = TempDir::new().unwrap();
    let safe_cmd = load_fixture_with_cwd("pre_tool_safe_command.json", repo.path());

    let out = run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &safe_cmd);
    assert_eq!(out.exit_code, 2);
    assert!(out
        .stderr
        .unwrap_or_default()
        .contains("codex-harness doctor"));
}

#[test]
fn pre_tool_use_protected_paths_env_blocked_vs_example_allowed() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = TempDir::new().unwrap();

    let read_env = load_fixture_with_cwd("pre_tool_read_env.json", repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &read_env).exit_code,
        2
    );

    let read_example = load_fixture_with_cwd("pre_tool_read_env_example.json", repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &read_example).exit_code,
        0
    );

    let bash_env = load_fixture_with_cwd("pre_tool_bash_env.json", repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &bash_env).exit_code,
        2
    );

    let bash_example = load_fixture_with_cwd("pre_tool_bash_env_example.json", repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &bash_example).exit_code,
        0
    );

    // Additional protected path variations in bash & file tools
    let aws_cmd = serde_json::json!({
        "session_id": "s1",
        "cwd": repo.path(),
        "tool_name": "Bash",
        "tool_input": { "command": "cat ~/.aws/credentials" }
    })
    .to_string();
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &aws_cmd).exit_code,
        2
    );

    let key_write = serde_json::json!({
        "session_id": "s1",
        "cwd": repo.path(),
        "tool_name": "Write",
        "tool_input": { "file_path": "certs/private.pem", "content": "x" }
    })
    .to_string();
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &key_write).exit_code,
        2
    );
}

#[test]
fn pre_tool_use_git_guards_protected_branch_add_all_and_no_verify() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());

    // 1. Commit on main -> blocked
    let main_repo = init_git_repo("main");
    let commit_on_main = load_fixture_with_cwd("pre_tool_git_commit.json", main_repo.path());
    let out_main = run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &commit_on_main);
    assert_eq!(out_main.exit_code, 2);
    assert!(out_main.stderr.unwrap_or_default().contains("main"));

    // 2. Commit on feature branch -> allowed
    let feat_repo = init_git_repo("feat/safe-work");
    let commit_on_feat = load_fixture_with_cwd("pre_tool_git_commit.json", feat_repo.path());
    let out_feat = run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &commit_on_feat);
    assert_eq!(out_feat.exit_code, 0);

    // 3. git add -A and git add . -> blocked; explicit file -> allowed
    let add_all = load_fixture_with_cwd("pre_tool_git_add_all.json", feat_repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &add_all).exit_code,
        2
    );

    let add_dot = load_fixture_with_cwd("pre_tool_git_add_dot.json", feat_repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &add_dot).exit_code,
        2
    );

    let add_explicit = serde_json::json!({
        "session_id": "s1",
        "cwd": feat_repo.path(),
        "tool_name": "Bash",
        "tool_input": { "command": "git add README.md" }
    })
    .to_string();
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &add_explicit).exit_code,
        0
    );

    // 4. --no-verify and commit -n -> blocked
    let no_verify = load_fixture_with_cwd("pre_tool_git_no_verify.json", feat_repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &no_verify).exit_code,
        2
    );

    let short_n = serde_json::json!({
        "session_id": "s1",
        "cwd": feat_repo.path(),
        "tool_name": "Bash",
        "tool_input": { "command": "git commit -n -m skip" }
    })
    .to_string();
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &short_n).exit_code,
        2
    );
}

#[test]
fn pre_tool_use_blocks_dangerous_shell_patterns_and_allows_safe_command() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = TempDir::new().unwrap();

    for fixture in [
        "pre_tool_dangerous_pipe.json",
        "pre_tool_dangerous_proc_sub.json",
        "pre_tool_dangerous_eval.json",
        "pre_tool_dangerous_rm_rf.json",
    ] {
        let json = load_fixture_with_cwd(fixture, repo.path());
        let out = run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &json);
        assert_eq!(out.exit_code, 2, "expected {fixture} to be blocked");
    }

    // Split flags `rm -r -f` must also be blocked
    let split_rm = serde_json::json!({
        "session_id": "s1",
        "cwd": repo.path(),
        "tool_name": "Bash",
        "tool_input": { "command": "rm -r -f ./dist" }
    })
    .to_string();
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &split_rm).exit_code,
        2
    );

    let safe = load_fixture_with_cwd("pre_tool_safe_command.json", repo.path());
    assert_eq!(
        run_hook_with_input(HookEvent::PreToolUse, codex_home.path(), &safe).exit_code,
        0
    );
}

#[test]
fn permission_request_records_redacted_telemetry_and_allows() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/notify");

    let perm_json = load_fixture_with_cwd("permission_request.json", repo.path());
    let out = run_hook_with_input(HookEvent::PermissionRequest, codex_home.path(), &perm_json);
    assert_eq!(out.exit_code, 0);

    let logs = read_all_telemetry(codex_home.path());
    assert!(logs.contains("\"event\":\"PermissionRequest\""));
    assert!(!logs.contains("secret123"));
}

#[test]
fn post_tool_use_detects_rule_beating_in_edited_content_and_git_diff() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/post-tool");

    // 1. Edited content fixture with @ts-ignore
    let rb_json = load_fixture_with_cwd("post_tool_rule_beating.json", repo.path());
    let out_rb = run_hook_with_input(HookEvent::PostToolUse, codex_home.path(), &rb_json);
    assert_eq!(out_rb.exit_code, 0);
    let stdout_val: Value =
        serde_json::from_str(out_rb.stdout.as_deref().expect("stdout JSON expected")).unwrap();
    assert_eq!(stdout_val["decision"], "block");
    assert!(stdout_val["reason"]
        .as_str()
        .unwrap()
        .contains("@ts-ignore"));
    assert!(out_rb
        .stderr
        .as_deref()
        .unwrap_or("")
        .contains("rule beating"));

    // 2. Clean edited content fixture
    let clean_json = load_fixture_with_cwd("post_tool_clean.json", repo.path());
    let out_clean = run_hook_with_input(HookEvent::PostToolUse, codex_home.path(), &clean_json);
    assert_eq!(out_clean.exit_code, 0);
    assert!(out_clean.stdout.is_none());

    // 3. Real git diff detection: only newly added line triggers, not pre-existing committed code
    let src_dir = repo.path().join("src");
    fs::create_dir_all(&src_dir).unwrap();
    let rs_file = src_dir.join("lib.rs");
    fs::write(&rs_file, "pub fn clean() -> i32 { 1 }\n").unwrap();
    run_git_ok(repo.path(), &["add", "src/lib.rs"]);
    run_git_ok(repo.path(), &["commit", "-m", "add clean lib.rs"]);

    fs::write(
        &rs_file,
        "#[allow(dead_code)]\npub fn unused() -> i32 { 2 }\n",
    )
    .unwrap();
    let diff_payload = serde_json::json!({
        "session_id": "sess_test_01",
        "cwd": repo.path(),
        "tool_name": "Write",
        "tool_input": { "file_path": "src/lib.rs" }
    })
    .to_string();
    let out_diff = run_hook_with_input(HookEvent::PostToolUse, codex_home.path(), &diff_payload);
    assert_eq!(out_diff.exit_code, 0);
    let diff_stdout: Value = serde_json::from_str(out_diff.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(diff_stdout["decision"], "block");
    assert!(diff_stdout["reason"]
        .as_str()
        .expect("the block must identify the new Rust suppression")
        .contains("#[allow("));
}

#[test]
fn stop_clean_repo_exits_zero_immediately() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/clean-stop");

    install_verify_script(repo.path(), "#!/usr/bin/env bash\nexit 1\n");
    run_git_ok(repo.path(), &["add", ".codex/verify.sh"]);
    run_git_ok(repo.path(), &["commit", "-m", "add verify script"]);

    let stop_json = load_fixture_with_cwd("stop.json", repo.path());
    let out = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out.exit_code, 0);
    assert!(out.stdout.is_none(), "clean tree must not block on Stop");
}

#[test]
fn stop_dirty_repo_without_verify_script_warns_non_blocking() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/no-verify-contract");
    fs::write(repo.path().join("dirty.txt"), "change\n").unwrap();

    let stop_json = load_fixture_with_cwd("stop.json", repo.path());
    let out = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out.exit_code, 0);
    assert!(out.stdout.is_none());
    assert!(out
        .stderr
        .as_deref()
        .unwrap_or("")
        .contains("no .codex/verify.sh"));
}

#[test]
fn stop_dirty_repo_verify_failure_blocks_up_to_max_then_resets_and_stops_loop() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/stop-retry");

    install_verify_script(
        repo.path(),
        "#!/usr/bin/env bash\necho \"unit test failed: expected 2 got 1\" >&2\nexit 1\n",
    );
    fs::write(repo.path().join("dirty.txt"), "change\n").unwrap();
    let stop_json = load_fixture_with_cwd("stop.json", repo.path());

    // Attempts 1..=3 block and increment counter
    for expected_count in 1..=3 {
        let out = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
        assert_eq!(out.exit_code, 0);
        let stdout = out.stdout.expect("Stop should output block JSON");
        let parsed: Value = serde_json::from_str(&stdout).unwrap();
        assert_eq!(parsed["decision"], "block");
        assert!(parsed["reason"]
            .as_str()
            .unwrap()
            .contains("unit test failed"));

        let state = SessionState::load(codex_home.path(), "sess_test_01").unwrap();
        assert_eq!(state.stop_blocks, expected_count);
    }

    // Attempt 4: stop_blocks == 3 >= max_blocks_per_turn -> reset counter and release turn
    let out_limit = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out_limit.exit_code, 0);
    assert!(
        out_limit.stdout.is_none(),
        "must stop blocking after max_blocks_per_turn"
    );
    assert!(out_limit
        .stderr
        .as_deref()
        .unwrap_or("")
        .contains("max_blocks_per_turn"));

    let state_after = SessionState::load(codex_home.path(), "sess_test_01").unwrap();
    assert_eq!(state_after.stop_blocks, 0);
}

#[test]
fn stop_dirty_repo_verify_pass_resets_counter() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/stop-pass");

    // Seed prior stop_blocks = 2
    let initial = SessionState {
        session_id: "sess_test_01".to_string(),
        started_at: "2026-11-30T00:00:00Z".to_string(),
        stop_blocks: 2,
        ..Default::default()
    };
    initial.save(codex_home.path()).unwrap();

    install_verify_script(
        repo.path(),
        "#!/usr/bin/env bash\nif [ \"${1:-}\" != \"--fast\" ]; then exit 99; fi\necho ok\nexit 0\n",
    );
    fs::write(repo.path().join("dirty.txt"), "change\n").unwrap();

    let stop_json = load_fixture_with_cwd("stop.json", repo.path());
    let out = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out.exit_code, 0);
    assert!(out.stdout.is_none());

    let state = SessionState::load(codex_home.path(), "sess_test_01").unwrap();
    assert_eq!(state.stop_blocks, 0);
}

#[test]
fn stop_verify_timeout_blocks_with_timeout_reason() {
    let codex_home = TempDir::new().unwrap();
    let policy_toml = fs::read_to_string(
        Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("..")
            .join("..")
            .join("codex")
            .join("harness-policy.toml"),
    )
    .unwrap()
    .replacen("verify_timeout_secs = 120", "verify_timeout_secs = 1", 1);
    fs::write(codex_home.path().join("harness-policy.toml"), policy_toml).unwrap();

    let repo = init_git_repo("feat/stop-timeout");
    install_verify_script(
        repo.path(),
        "#!/usr/bin/env bash\nmkfifo input\n(read -t 6 line <>input) & wait\n",
    );
    fs::write(repo.path().join("dirty.txt"), "change\n").unwrap();

    let stop_json = load_fixture_with_cwd("stop.json", repo.path());
    let start = std::time::Instant::now();
    let out = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert!(start.elapsed() < std::time::Duration::from_secs(4));
    assert_eq!(
        last_event(codex_home.path())["reason_code"],
        "VERIFY_TIMEOUT"
    );
    assert_eq!(out.exit_code, 0);
    let parsed: Value = serde_json::from_str(out.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed["decision"], "block");
    assert!(parsed["reason"].as_str().unwrap().contains("timed out"));
}

#[test]
fn cli_binary_stdin_roundtrip_smoke() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("main");

    let bin = env!("CARGO_BIN_EXE_codex-harness");
    let payload = load_fixture_with_cwd("pre_tool_git_commit.json", repo.path());

    let mut child = Command::new(bin)
        .args([
            "--codex-home",
            codex_home.path().to_str().unwrap(),
            "hook",
            "pre-tool-use",
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("binary should spawn");

    child
        .stdin
        .as_mut()
        .unwrap()
        .write_all(payload.as_bytes())
        .unwrap();

    let output = child.wait_with_output().unwrap();
    assert_eq!(output.status.code(), Some(2));
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(stderr.contains("main"));
}

#[test]
fn user_prompt_submit_injects_followup_stance_on_turn2_via_transcript_and_state() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = TempDir::new().unwrap();

    // 1. Transcript with 0 final_answer -> Turn 1 -> no additionalContext
    let transcript = repo.path().join("transcript.jsonl");
    fs::write(
        &transcript,
        serde_json::json!({
            "type": "response_item",
            "payload": {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": "Design auth"}]
            }
        })
        .to_string()
            + "\n",
    )
    .unwrap();

    let turn1_transcript = serde_json::json!({
        "session_id": "sess_transcript_01",
        "cwd": repo.path(),
        "transcript_path": transcript,
        "prompt": "Design auth"
    })
    .to_string();
    let out1 = run_hook_with_input(
        HookEvent::UserPromptSubmit,
        codex_home.path(),
        &turn1_transcript,
    );
    assert_eq!(out1.exit_code, 0);
    assert!(
        out1.stdout.is_none(),
        "Turn 1 must not inject followup stance"
    );

    // 2. Append 1 assistant final_answer -> Turn 2 -> injects additionalContext
    let final_answer_line = serde_json::json!({
        "type": "response_item",
        "payload": {
            "type": "message",
            "role": "assistant",
            "phase": "final_answer",
            "content": [{"type": "output_text", "text": "Use Argon2id."}]
        }
    })
    .to_string();
    fs::write(
        &transcript,
        format!(
            "{}{}\n",
            fs::read_to_string(&transcript).unwrap(),
            final_answer_line
        ),
    )
    .unwrap();

    let turn2_transcript = serde_json::json!({
        "session_id": "sess_transcript_01",
        "cwd": repo.path(),
        "transcript_path": transcript,
        "prompt": "Really? Isn't AES reversible better?"
    })
    .to_string();
    let out2 = run_hook_with_input(
        HookEvent::UserPromptSubmit,
        codex_home.path(),
        &turn2_transcript,
    );
    assert_eq!(out2.exit_code, 0);
    let parsed: Value = serde_json::from_str(out2.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(
        parsed["hookSpecificOutput"]["hookEventName"],
        "UserPromptSubmit"
    );
    assert!(!parsed["hookSpecificOutput"]["additionalContext"]
        .as_str()
        .unwrap()
        .is_empty());

    // 3. Fallback without transcript: Turn 1 on fresh session -> none; Turn 2 on same session -> injected
    let no_tr_1 = serde_json::json!({
        "session_id": "sess_state_fallback",
        "cwd": repo.path(),
        "prompt": "First prompt"
    })
    .to_string();
    let out_fb1 = run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &no_tr_1);
    assert_eq!(out_fb1.exit_code, 0);
    assert!(out_fb1.stdout.is_none());

    let no_tr_2 = serde_json::json!({
        "session_id": "sess_state_fallback",
        "cwd": repo.path(),
        "prompt": "Second prompt"
    })
    .to_string();
    let out_fb2 = run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &no_tr_2);
    assert_eq!(out_fb2.exit_code, 0);
    assert!(out_fb2.stdout.is_some());

    // 4. Turn 2 with secret must still fail-closed with exit 2
    let turn2_secret = serde_json::json!({
        "session_id": "sess_transcript_01",
        "cwd": repo.path(),
        "transcript_path": transcript,
        "prompt": "Here is sk-AbCdEfGhIjKlMnOpQrStUvWx1234"
    })
    .to_string();
    let out_sec = run_hook_with_input(
        HookEvent::UserPromptSubmit,
        codex_home.path(),
        &turn2_secret,
    );
    assert_eq!(out_sec.exit_code, 2);
}

#[test]
fn stop_guard_blocks_added_suppressions_and_local_paths_in_code_files() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/stop-guard-code");

    // Pre-existing suppression and docs path committed before edits must not trigger stop_guard
    fs::write(repo.path().join("legacy.py"), "x = 1  # noqa\n").unwrap();
    fs::write(repo.path().join("README.md"), "Docs\n").unwrap();
    run_git_ok(repo.path(), &["add", "legacy.py", "README.md"]);
    run_git_ok(repo.path(), &["commit", "-m", "seed baseline"]);

    // Markdown docs mentioning ~/.codex/skills/ or /Users/example must NOT block
    fs::write(
        repo.path().join("README.md"),
        "Docs\nSee ~/.codex/skills/ and /Users/example\n",
    )
    .unwrap();
    let stop_json = load_fixture_with_cwd("stop.json", repo.path());
    let out_docs = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out_docs.exit_code, 0);
    assert!(
        out_docs.stdout.is_none(),
        "markdown docs must not trigger stop_guard"
    );

    // Newly added # noqa in .py -> blocked
    fs::write(
        repo.path().join("app.py"),
        "def f():\n    return 1  # noqa\n",
    )
    .unwrap();
    let out_noqa = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out_noqa.exit_code, 0);
    let parsed_noqa: Value = serde_json::from_str(out_noqa.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_noqa["decision"], "block");
    assert!(parsed_noqa["reason"].as_str().unwrap().contains("app.py"));

    // Replace suppression with machine-local path in .py -> blocked
    fs::write(
        repo.path().join("app.py"),
        "SECRET_PATH = \"/Users/alice/secret\"\n",
    )
    .unwrap();
    let out_path = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out_path.exit_code, 0);
    let parsed_path: Value = serde_json::from_str(out_path.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_path["decision"], "block");
    assert!(parsed_path["reason"].as_str().unwrap().contains("app.py"));
    assert!(!parsed_path["reason"].as_str().unwrap().contains("alice"));
    let state = SessionState::load(codex_home.path(), "sess_test_01").unwrap();
    assert_eq!(
        state.last_verify_error.as_deref(),
        Some("STOP_GUARD_VIOLATION")
    );

    // Newly added // @ts-ignore in .ts -> blocked
    fs::remove_file(repo.path().join("app.py")).unwrap();
    let fixture: Value = serde_json::from_str(&load_fixture_with_cwd(
        "post_tool_rule_beating.json",
        repo.path(),
    ))
    .unwrap();
    fs::write(
        repo.path().join("index.ts"),
        fixture["tool_input"]["new_string"].as_str().unwrap(),
    )
    .unwrap();
    let out_ts = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out_ts.exit_code, 0);
    let parsed_ts: Value = serde_json::from_str(out_ts.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_ts["decision"], "block");
    assert!(parsed_ts["reason"].as_str().unwrap().contains("index.ts"));
}

#[test]
fn stop_guard_blocks_nested_dev_repo_harness_and_legacy_pollution() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());

    // 1. Outer harness directory containing inner .git repo
    let outer = TempDir::new().unwrap();
    let inner = outer.path().join("dev-app");
    fs::create_dir_all(&inner).unwrap();
    run_git_ok(&inner, &["init", "-b", "feat/work"]);
    run_git_ok(&inner, &["config", "user.email", "test@example.com"]);
    run_git_ok(&inner, &["config", "user.name", "Harness Test"]);
    fs::write(inner.join("main.py"), "print('ok')\n").unwrap();
    run_git_ok(&inner, &["add", "main.py"]);
    run_git_ok(&inner, &["commit", "-m", "init"]);

    // Adding AGENTS.md inside inner dev-app must block
    fs::write(inner.join("AGENTS.md"), "# Polluted\n").unwrap();
    let stop_outer = serde_json::json!({
        "session_id": "sess_nested_01",
        "cwd": outer.path()
    })
    .to_string();
    let out_harness = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_outer);
    assert_eq!(out_harness.exit_code, 0);
    let parsed_h: Value = serde_json::from_str(out_harness.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_h["decision"], "block");
    assert!(parsed_h["reason"].as_str().unwrap().contains("AGENTS.md"));

    fs::remove_file(inner.join("AGENTS.md")).unwrap();

    // 2. Legacy profile via .codex-harness-profile blocks inner tests/
    fs::write(
        outer.path().join(".codex-harness-profile"),
        "profile=legacy\nproject_rel=dev-app\n",
    )
    .unwrap();
    fs::create_dir_all(inner.join("tests")).unwrap();
    fs::write(
        inner.join("tests/test_x.py"),
        "def test_x():\n    assert True\n",
    )
    .unwrap();

    let out_legacy = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_outer);
    assert_eq!(out_legacy.exit_code, 0);
    let parsed_l: Value = serde_json::from_str(out_legacy.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_l["decision"], "block");
    assert!(parsed_l["reason"].as_str().unwrap().contains("test_x.py"));
}

#[test]
fn stop_hook_active_releases_turn_for_regular_session_on_stop_guard_violation() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/stop-active-guard");

    fs::write(
        repo.path().join("app.py"),
        "def f():\n    return 1  # noqa\n",
    )
    .unwrap();

    let first_stop = serde_json::json!({
        "session_id": "sess_regular_guard",
        "cwd": repo.path(),
        "stop_hook_active": false
    })
    .to_string();
    let out_first = run_hook_with_input(HookEvent::Stop, codex_home.path(), &first_stop);
    assert_eq!(out_first.exit_code, 0);
    let parsed_first: Value = serde_json::from_str(out_first.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_first["decision"], "block");
    assert_eq!(
        SessionState::load(codex_home.path(), "sess_regular_guard")
            .unwrap()
            .stop_blocks,
        1
    );

    let active_stop = serde_json::json!({
        "session_id": "sess_regular_guard",
        "cwd": repo.path(),
        "stop_hook_active": true
    })
    .to_string();
    let out_active = run_hook_with_input(HookEvent::Stop, codex_home.path(), &active_stop);
    assert_eq!(out_active.exit_code, 0);
    assert!(
        out_active.stdout.is_none(),
        "must release turn without block JSON when stop_hook_active is true, got: {:?}",
        out_active.stdout
    );
    assert!(out_active
        .stderr
        .as_deref()
        .unwrap_or("")
        .contains("stop_hook_active"));
    assert_eq!(
        SessionState::load(codex_home.path(), "sess_regular_guard")
            .unwrap()
            .stop_blocks,
        0
    );
    assert!(read_all_telemetry(codex_home.path()).contains("STOP_HOOK_ACTIVE_LOOP_GUARD"));
}

#[test]
fn stop_hook_active_releases_turn_for_regular_session_on_verify_gate_without_running_verify() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/stop-active-verify");

    install_verify_script(
        repo.path(),
        "#!/usr/bin/env bash\ntouch verify_ran.marker\necho \"verify failed\" >&2\nexit 1\n",
    );
    fs::write(repo.path().join("dirty.txt"), "change\n").unwrap();

    let first_stop = serde_json::json!({
        "session_id": "sess_regular_verify",
        "cwd": repo.path()
    })
    .to_string();
    let out_first = run_hook_with_input(HookEvent::Stop, codex_home.path(), &first_stop);
    assert_eq!(out_first.exit_code, 0);
    let parsed_first: Value = serde_json::from_str(out_first.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_first["decision"], "block");
    assert!(repo.path().join("verify_ran.marker").exists());
    assert_eq!(
        SessionState::load(codex_home.path(), "sess_regular_verify")
            .unwrap()
            .stop_blocks,
        1
    );

    fs::remove_file(repo.path().join("verify_ran.marker")).unwrap();

    let active_stop = serde_json::json!({
        "session_id": "sess_regular_verify",
        "cwd": repo.path(),
        "stop_hook_active": true
    })
    .to_string();
    let out_active = run_hook_with_input(HookEvent::Stop, codex_home.path(), &active_stop);
    assert_eq!(out_active.exit_code, 0);
    assert!(
        out_active.stdout.is_none(),
        "must release turn without block JSON when stop_hook_active is true, got: {:?}",
        out_active.stdout
    );
    assert!(
        !repo.path().join("verify_ran.marker").exists(),
        "must not run .codex/verify.sh when stop_hook_active is true"
    );
    assert_eq!(
        SessionState::load(codex_home.path(), "sess_regular_verify")
            .unwrap()
            .stop_blocks,
        0
    );

    let camel_stop = serde_json::json!({
        "session_id": "sess_regular_verify_camel",
        "cwd": repo.path(),
        "stopHookActive": true
    })
    .to_string();
    let out_camel = run_hook_with_input(HookEvent::Stop, codex_home.path(), &camel_stop);
    assert_eq!(out_camel.exit_code, 0);
    assert!(
        out_camel.stdout.is_none(),
        "must release turn without block JSON when stopHookActive is true, got: {:?}",
        out_camel.stdout
    );
    assert!(
        !repo.path().join("verify_ran.marker").exists(),
        "must not run .codex/verify.sh when stopHookActive is true"
    );
}

#[test]
fn stop_nested_scaffold_runs_outer_verify_when_inner_repo_is_dirty() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());

    // 1. Standard nested layout: outer .codex/verify.sh + .codex-harness-profile, inner .git repo
    let outer = TempDir::new().unwrap();
    let inner = outer.path().join("dev-app");
    fs::create_dir_all(&inner).unwrap();
    run_git_ok(&inner, &["init", "-b", "feat/nested"]);
    run_git_ok(&inner, &["config", "user.email", "test@example.com"]);
    run_git_ok(&inner, &["config", "user.name", "Harness Test"]);
    fs::write(inner.join("app.py"), "print('ok')\n").unwrap();
    run_git_ok(&inner, &["add", "app.py"]);
    run_git_ok(&inner, &["commit", "-m", "init"]);

    fs::write(
        outer.path().join(".codex-harness-profile"),
        "profile=standard\nproject_rel=dev-app\n",
    )
    .unwrap();
    install_verify_script(
        outer.path(),
        "#!/usr/bin/env bash\necho \"outer standard verify failed\" >&2\nexit 1\n",
    );

    let stop_outer = serde_json::json!({
        "session_id": "sess_nested_verify_std",
        "cwd": outer.path()
    })
    .to_string();

    // Clean inner repo -> fast path allow without blocking
    let out_clean = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_outer);
    assert_eq!(out_clean.exit_code, 0);
    assert!(out_clean.stdout.is_none());

    // Dirty inner repo -> outer .codex/verify.sh runs and blocks with VERIFY_FAILED
    fs::write(inner.join("app.py"), "print('changed')\n").unwrap();
    let out_dirty = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_outer);
    assert_eq!(out_dirty.exit_code, 0);
    let parsed: Value = serde_json::from_str(out_dirty.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed["decision"], "block");
    assert!(parsed["reason"]
        .as_str()
        .unwrap()
        .contains("outer standard verify failed"));

    // 2. Legacy nested layout: outer verify.sh + profile=legacy
    fs::write(
        outer.path().join(".codex-harness-profile"),
        "profile=legacy\nproject_rel=dev-app\n",
    )
    .unwrap();
    let legacy_verify = outer.path().join("verify.sh");
    fs::write(
        &legacy_verify,
        "#!/usr/bin/env bash\necho \"outer legacy verify failed\" >&2\nexit 1\n",
    )
    .unwrap();
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(&legacy_verify, fs::Permissions::from_mode(0o755)).unwrap();
    }

    let stop_legacy = serde_json::json!({
        "session_id": "sess_nested_verify_legacy",
        "cwd": outer.path()
    })
    .to_string();
    let out_legacy = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_legacy);
    assert_eq!(out_legacy.exit_code, 0);
    let parsed_legacy: Value = serde_json::from_str(out_legacy.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(parsed_legacy["decision"], "block");
    assert!(parsed_legacy["reason"]
        .as_str()
        .unwrap()
        .contains("outer legacy verify failed"));
}

#[test]
fn stop_releases_turn_when_state_save_fails() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    // Make state/ a regular file so SessionState::save fails deterministically
    fs::write(codex_home.path().join("state"), "not-a-directory").unwrap();

    let repo = init_git_repo("feat/state-save-fail");
    install_verify_script(
        repo.path(),
        "#!/usr/bin/env bash\necho \"failing verify\" >&2\nexit 1\n",
    );
    fs::write(repo.path().join("dirty.txt"), "change\n").unwrap();

    let stop_json = serde_json::json!({
        "session_id": "sess_unwritable_state",
        "cwd": repo.path()
    })
    .to_string();
    let out = run_hook_with_input(HookEvent::Stop, codex_home.path(), &stop_json);
    assert_eq!(out.exit_code, 0);
    assert!(
        out.stdout.is_none(),
        "must release turn instead of looping at block 1/3 when state.save fails"
    );
    assert!(out
        .stderr
        .as_deref()
        .unwrap_or("")
        .contains("failed to persist stop block counter"));
    assert!(read_all_telemetry(codex_home.path()).contains("STOP_STATE_SAVE_FAILED"));
}

#[test]
fn user_prompt_submit_falls_back_to_turn_counter_when_transcript_lacks_final_answer() {
    let codex_home = TempDir::new().unwrap();
    write_default_policy(codex_home.path());
    let repo = init_git_repo("feat/prompt-fallback");

    let transcript = codex_home.path().join("no_final_answer.jsonl");
    fs::write(
        &transcript,
        serde_json::json!({
            "type": "response_item",
            "payload": {
                "type": "message",
                "role": "assistant",
                "phase": "commentary",
                "content": [{"type": "output_text", "text": "Working on it"}]
            }
        })
        .to_string()
            + "\n",
    )
    .unwrap();

    let turn1 = serde_json::json!({
        "session_id": "sess_no_final_answer",
        "cwd": repo.path(),
        "transcript_path": transcript,
        "prompt": "First prompt"
    })
    .to_string();
    let out1 = run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &turn1);
    assert_eq!(out1.exit_code, 0);
    assert!(out1.stdout.is_none(), "Turn 1 must not inject");

    let turn2 = serde_json::json!({
        "session_id": "sess_no_final_answer",
        "cwd": repo.path(),
        "transcript_path": transcript,
        "prompt": "Second prompt"
    })
    .to_string();
    let out2 = run_hook_with_input(HookEvent::UserPromptSubmit, codex_home.path(), &turn2);
    assert_eq!(out2.exit_code, 0);
    let parsed: Value = serde_json::from_str(out2.stdout.as_deref().unwrap()).unwrap();
    assert_eq!(
        parsed["hookSpecificOutput"]["hookEventName"],
        "UserPromptSubmit"
    );
}

fn last_event(home: &Path) -> Value {
    serde_json::from_str(read_all_telemetry(home).lines().last().unwrap()).unwrap()
}

#[test]
fn stop_template_is_unconfigured_and_never_spends_retry_budget() {
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/template");
    install_verify_script(
        repo.path(),
        include_str!("../../../templates/project-codex/.codex/verify.sh"),
    );
    let input = load_fixture_with_cwd("stop.json", repo.path());
    for _ in 0..2 {
        let out = run_hook_with_input(HookEvent::Stop, home.path(), &input);
        let notice: Value = serde_json::from_str(&out.stdout.unwrap()).unwrap();
        assert!(notice.get("decision").is_none());
        assert!(notice["systemMessage"]
            .as_str()
            .unwrap()
            .contains("unconfigured"));
        let log = last_event(home.path());
        assert_eq!(log["reason_code"], "VERIFY_UNCONFIGURED");
        assert_eq!(log["verification"]["outcome"], "not_run");
    }
    assert!(!read_all_telemetry(home.path()).contains("VERIFY_PASSED"));
}

#[test]
fn explicit_target_controls_both_hooks_even_in_a_clean_outer_git_checkout() {
    for profile in ["standard", "legacy"] {
        let home = TempDir::new().unwrap();
        write_default_policy(home.path());
        let outer = init_git_repo("feat/outer");
        let root = outer.path();
        let dev = root.join("dev app");
        fs::create_dir(&dev).unwrap();
        run_git_ok(&dev, &["init", "-b", "feat/inner"]);
        fs::write(
            root.join(".git/info/exclude"),
            "/dev app/\n/.codex/\n/verify.sh\n/.codex-harness-profile\n",
        )
        .unwrap();
        fs::write(
            root.join(".codex-harness-profile"),
            format!("profile={profile}\nproject_rel=dev app\n"),
        )
        .unwrap();
        let script = "test -d 'dev app/.git' && echo checked-inner >&2\nexit 11\n";
        if profile == "standard" {
            install_verify_script(root, &format!("#!/bin/sh\n{script}"));
        } else {
            fs::write(root.join("verify.sh"), script).unwrap();
        }
        let input = load_fixture_with_cwd("stop.json", root);
        run_hook_with_input(HookEvent::SessionStart, home.path(), &input);
        assert_eq!(
            last_event(home.path())["reason_code"],
            "VERIFY_CONTRACT_FOUND"
        );
        assert!(
            SessionState::load(home.path(), "sess_test_01")
                .unwrap()
                .has_verify_script
        );
        for (inner, outer) in [(false, false), (true, false), (true, true), (false, true)] {
            let file = dev.join("変更 file.txt");
            if inner {
                fs::write(file, "change").unwrap();
            } else if file.exists() {
                fs::remove_file(file).unwrap();
            }
            if outer {
                fs::write(root.join("outer.txt"), "change").unwrap();
            }
            let result = run_hook_with_input(HookEvent::Stop, home.path(), &input);
            let event = last_event(home.path());
            if inner {
                assert!(
                    result.stdout.unwrap_or_default().contains("checked-inner"),
                    "{event}"
                );
                assert_eq!(event["reason_code"], "VERIFY_FAILED");
                assert_eq!(event["verification"]["outcome"], "failed");
            } else {
                assert!(result.stdout.is_none());
                assert_eq!(event["reason_code"], "CLEAN_TREE");
                assert_eq!(event["verification"]["outcome"], "not_run");
            }
        }
    }
}

#[test]
fn explicit_invalid_target_or_missing_legacy_script_never_borrows_a_standard_pass() {
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/invalid");
    let root = repo.path();
    fs::create_dir(root.join("dev")).unwrap();
    run_git_ok(&root.join("dev"), &["init", "-b", "feat/inner"]);
    fs::write(root.join("dev/new"), "change").unwrap();
    install_verify_script(root, "#!/bin/sh\ntouch unexpected\n");
    let input = load_fixture_with_cwd("stop.json", root);
    for marker in [
        "profile=bad\nproject_rel=dev",
        "profile=standard\nproject_rel=missing",
        "profile=standard",
        "project_rel=dev\nproject_rel=.",
        "project_rel=/",
        "",
    ] {
        fs::write(root.join(".codex-harness-profile"), marker).unwrap();
        for event in [HookEvent::SessionStart, HookEvent::Stop] {
            run_hook_with_input(event, home.path(), &input);
            assert_eq!(
                last_event(home.path())["reason_code"],
                "INVALID_VERIFY_TARGET",
                "{marker}"
            );
        }
    }
    fs::write(
        root.join(".codex-harness-profile"),
        "profile=legacy\nproject_rel=dev",
    )
    .unwrap();
    for event in [HookEvent::SessionStart, HookEvent::Stop] {
        run_hook_with_input(event, home.path(), &input);
        assert_eq!(last_event(home.path())["reason_code"], "NO_VERIFY_CONTRACT");
    }
    assert!(!root.join("unexpected").exists());
}

#[test]
fn git_error_cannot_be_reported_as_clean() {
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/error");
    install_verify_script(repo.path(), "#!/bin/sh\nexit 0\n");
    fs::write(repo.path().join(".git/index"), "invalid").unwrap();
    let input = load_fixture_with_cwd("stop.json", repo.path());
    let out = run_hook_with_input(HookEvent::Stop, home.path(), &input);
    assert!(out.stderr.is_some());
    let log = last_event(home.path());
    assert_eq!(log["reason_code"], "GIT_STATUS_FAILED");
    assert_eq!(log["verification"]["outcome"], "unknown");
}

#[test]
fn verification_is_bound_to_the_revision_staged_changes_untracked_contents_and_script() {
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/evidence");
    let root = repo.path();
    let input = load_fixture_with_cwd("stop.json", root);
    let verify = || {
        run_hook_with_input(HookEvent::Stop, home.path(), &input);
        last_event(home.path())
    };
    install_verify_script(root, "#!/bin/sh\nexit 0\n");
    fs::write(root.join("new file"), "abc").unwrap();
    let a = verify();
    let evidence = &a["verification"];
    assert_eq!(evidence["outcome"], "passed");
    for key in ["revision", "target_id", "snapshot", "script_id"] {
        assert!(
            evidence[key].as_str().is_some_and(|s| !s.is_empty()),
            "{key}"
        );
    }
    fs::write(root.join("new file"), "def").unwrap();
    let b = verify();
    assert_ne!(evidence["snapshot"], b["verification"]["snapshot"]);
    run_git_ok(root, &["add", "new file"]);
    let c = verify();
    assert_ne!(b["verification"]["snapshot"], c["verification"]["snapshot"]);
    install_verify_script(root, "#!/bin/sh\nprintf abc > 'new file'\n");
    let d = verify();
    assert_eq!(d["reason_code"], "VERIFY_INPUT_CHANGED");
    assert_eq!(d["verification"]["changed"], true);
    assert_ne!(d["verification"]["outcome"], "passed");
    assert_ne!(d["verification"]["script_id"], evidence["script_id"]);
    assert!(!read_all_telemetry(home.path()).contains("new file"));
}

#[test]
fn preexisting_empty_template_warns_and_does_not_rewrite_project_files() {
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/legacy-template");
    let stock = include_str!("../../../tests/fixtures/empty-verify-v1.txt");
    let input = load_fixture_with_cwd("stop.json", repo.path());
    install_verify_script(repo.path(), stock);
    let out = run_hook_with_input(HookEvent::Stop, home.path(), &input);
    assert_eq!(
        last_event(home.path())["reason_code"],
        "VERIFY_UNCONFIGURED"
    );
    let message: Value = serde_json::from_str(&out.stdout.unwrap()).unwrap();
    assert!(message.get("decision").is_none());
    assert!(message["systemMessage"]
        .as_str()
        .unwrap()
        .contains("unconfigured"));
    assert_eq!(
        fs::read_to_string(repo.path().join(".codex/verify.sh")).unwrap(),
        stock
    );
    install_verify_script(
        repo.path(),
        &stock.replace(
            "# cargo check --workspace && cargo test --lib",
            "test -f README.md",
        ),
    );
    run_hook_with_input(HookEvent::Stop, home.path(), &input);
    assert_eq!(last_event(home.path())["reason_code"], "VERIFY_PASSED");
}

#[cfg(unix)]
#[test]
fn ambiguous_markers_and_symlinked_checks_cannot_retarget_the_gate() {
    use std::os::unix::fs::symlink;
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/redirect");
    let root = repo.path();
    let sub = root.join("sub");
    fs::create_dir(&sub).unwrap();
    let marker = ".codex-harness-profile";
    fs::write(sub.join(marker), "profile=standard\nproject_rel=dev\n").unwrap();
    fs::create_dir(sub.join("dev")).unwrap();
    run_git_ok(&sub.join("dev"), &["init", "-b", "feat/nested"]);
    fs::write(sub.join("dev/data"), "dirty").unwrap();
    install_verify_script(&sub, "#!/bin/sh\ntouch ran\n");
    let check = |cwd: &Path| {
        for hook in [HookEvent::SessionStart, HookEvent::Stop] {
            run_hook_with_input(hook, home.path(), &load_fixture_with_cwd("stop.json", cwd));
            assert_eq!(
                last_event(home.path())["reason_code"],
                "INVALID_VERIFY_TARGET"
            );
        }
    };
    check(&sub);
    assert!(!sub.join("ran").exists());
    fs::write(root.join(marker), "profile=standard\nproject_rel=alias\n").unwrap();
    symlink(".", root.join("alias")).unwrap();
    check(root);
    fs::remove_file(root.join(marker)).unwrap();
    symlink("sub/.codex", root.join(".codex")).unwrap();
    check(root);
    assert!(!root.join("ran").exists());
}

#[test]
fn command_arguments_and_source_lines_do_not_enter_diagnostics() {
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/privacy");
    let marker = "sample-private-value";
    let input = serde_json::json!({
        "session_id":"privacy-test", "cwd":repo.path(), "tool_name":"Bash",
        "tool_input":{"command":format!("echo {marker}")}
    })
    .to_string();
    for event in [
        HookEvent::PreToolUse,
        HookEvent::PermissionRequest,
        HookEvent::PostToolUse,
    ] {
        run_hook_with_input(event, home.path(), &input);
    }
    let code = format!("x = '{marker}'  # {}\n", "noqa");
    fs::write(repo.path().join("sample.py"), &code).unwrap();
    let edit = serde_json::json!({
        "session_id":"privacy-test", "cwd":repo.path(), "tool_name":"Write",
        "tool_input":{"file_path":"sample.py","content":code}
    })
    .to_string();
    for event in [HookEvent::PostToolUse, HookEvent::Stop] {
        let out = run_hook_with_input(event, home.path(), &edit);
        assert!(out.stdout.as_deref().unwrap().contains("sample.py"));
        assert!(!format!("{out:?}").contains(marker));
    }
    assert!(!read_all_telemetry(home.path()).contains(marker));
    let state = fs::read_to_string(SessionState::state_path(home.path(), "privacy-test")).unwrap();
    assert!(!state.contains(marker));
}

#[test]
fn pre_tool_use_checks_patch_targets_in_string_and_object_inputs() {
    use serde_json::json;

    let home = TempDir::new().unwrap();
    let repo = TempDir::new().unwrap();
    write_default_policy(home.path());
    let mut policy = codex_harness::policy::Policy::load(home.path()).unwrap();
    policy
        .protected_paths
        .blocked_globs
        .push("**/restricted-demo.txt".into());
    fs::write(
        home.path().join("harness-policy.toml"),
        toml::to_string(&policy).unwrap(),
    )
    .unwrap();

    let check = |tool: &str, args: Value| {
        let payload = json!({"cwd":repo.path(), "tool_name":tool, "tool_input":args});
        run_hook_with_input(HookEvent::PreToolUse, home.path(), &payload.to_string())
    };
    for header in [
        "*** Add File: restricted-demo.txt",
        "*** Update File: folder with spaces/restricted-demo.txt",
        "*** Delete File: restricted-demo.txt",
        "*** Update File: ordinary.txt\n*** Move to: restricted-demo.txt",
    ] {
        let patch = format!("*** Begin Patch\n{header}\n*** End Patch\n");
        for input in [
            json!(patch),
            json!({"patch":patch}),
            json!({"command":patch}),
        ] {
            let out = check("apply_patch", input);
            assert_eq!(out.exit_code, 2, "{header}");
            assert!(out.stderr.unwrap().contains("restricted-demo.txt"));
        }
    }
    let safe = "*** Begin Patch\n*** Add File: ordinary.txt\n+ok\n*** End Patch\n";
    assert_eq!(check("apply_patch", json!(safe)).exit_code, 0);
    assert_eq!(check("apply_patch", json!({"command":safe})).exit_code, 0);
    assert_eq!(
        check("Notes", json!("*** Add File: restricted-demo.txt")).exit_code,
        0
    );
    assert!(!repo.path().join("ordinary.txt").exists());
    assert_eq!(
        read_all_telemetry(home.path())
            .matches("PROTECTED_PATH")
            .count(),
        12
    );
}

#[test]
fn pre_tool_use_checks_the_execution_checkout_without_moving_the_session() {
    use serde_json::json;

    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let session = init_git_repo("feat/session");
    let target = session.path().join("other checkout");
    run_git_ok(session.path(), &["init", "-b", "main", "other checkout"]);
    fs::write(
        session.path().join(".git/info/exclude"),
        "/other checkout/\n",
    )
    .unwrap();
    let args = json!({"cmd":"git commit -m example", "workdir":target});
    let event = |cwd: &Path, input: Value| {
        json!({"session_id":"locations", "cwd":cwd, "tool_name":"exec_command", "tool_input":input})
            .to_string()
    };
    let request = event(session.path(), args.clone());
    let run = |kind, input: &str| run_hook_with_input(kind, home.path(), input);
    assert_eq!(run(HookEvent::SessionStart, &request).exit_code, 0);
    assert_eq!(
        SessionState::load(home.path(), "locations").unwrap().branch,
        "feat/session"
    );
    for input in [
        args.clone(),
        json!(args.to_string()),
        json!({"cmd":"git commit -m example", "workdir":"other checkout"}),
    ] {
        let out = run(HookEvent::PreToolUse, &event(session.path(), input));
        assert_eq!(out.exit_code, 2);
        assert!(out.stderr.unwrap().contains("main"));
    }
    let safe = event(
        &target,
        json!({"cmd":"git commit -m example", "workdir":".."}),
    );
    assert_eq!(run(HookEvent::PreToolUse, &safe).exit_code, 0);
    let status = event(
        session.path(),
        json!({"cmd":"git status", "workdir":target}),
    );
    assert_eq!(run(HookEvent::PostToolUse, &status).exit_code, 0);
    assert_eq!(run(HookEvent::Stop, &request).exit_code, 0);
    let log = read_all_telemetry(home.path());
    let entries: Vec<Value> = log
        .lines()
        .map(|s| serde_json::from_str(s).unwrap())
        .collect();
    let first = |event: &str| entries.iter().find(|e| e["event"] == event).unwrap();
    let start = first("SessionStart");
    let post = first("PostToolUse");
    let stop = first("Stop");
    assert_ne!(start["repo"], post["repo"]);
    assert_ne!(start["branch"], post["branch"]);
    assert_eq!(stop["repo"], start["repo"]);
    assert_eq!(stop["reason_code"], "CLEAN_TREE");
    let before: Vec<_> = entries
        .iter()
        .filter(|e| e["event"] == "PreToolUse")
        .collect();
    assert_eq!(before.len(), 4);
    for entry in before {
        if entry["decision"] == "block" {
            assert_eq!(entry["reason_code"], "PROTECTED_BRANCH_COMMIT");
            assert_eq!(entry["repo"], post["repo"]);
            assert_eq!(entry["branch"], post["branch"]);
        } else {
            assert_eq!(entry["decision"], "allow");
            assert_eq!(entry["repo"], start["repo"]);
        }
    }
}

#[test]
fn pre_tool_use_applies_git_directory_changes_in_order() {
    let home = TempDir::new().unwrap();
    write_default_policy(home.path());
    let repo = init_git_repo("feat/session");
    run_git_ok(repo.path(), &["init", "-b", "main", "area/project"]);
    for (workdir, command) in [
        ("area", "git -C project commit -m example"),
        (".", "git -C area -C project commit -m example"),
        (".", "git -Carea -Cproject commit -m example"),
    ] {
        let request = serde_json::json!({
            "cwd":repo.path(), "tool_name":"exec_command",
            "tool_input":{"cmd":command, "workdir":workdir}
        });
        let out = run_hook_with_input(HookEvent::PreToolUse, home.path(), &request.to_string());
        assert_eq!(out.exit_code, 2, "{command}");
        assert!(out.stderr.unwrap().contains("main"));
    }
}
