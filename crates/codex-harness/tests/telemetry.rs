use codex_harness::cli::HookEvent;
use codex_harness::hooks::run_hook_with_input;
use serde_json::{json, Value};
use std::fs;
use std::io::Write;
use std::process::{Command, Stdio};

const POLICY: &str = include_str!("../../../codex/harness-policy.toml");

#[test]
fn role_tracks_the_agent_without_changing_policy_or_verification() {
    let project = tempfile::tempdir().unwrap();
    for (agent, role) in [(None, "standalone"), (Some("child"), "codex_subagent")] {
        let home = tempfile::tempdir().unwrap();
        let home = home.path();
        fs::write(home.join("harness-policy.toml"), POLICY).unwrap();
        for (hook, fixture, exit) in [
            (HookEvent::SessionStart, "session_start", 0),
            (HookEvent::PreToolUse, "pre_tool_git_add_all", 2),
            (HookEvent::UserPromptSubmit, "user_prompt_secret", 2),
            (HookEvent::Stop, "stop", 0),
        ] {
            let path = format!(
                "{}/../../tests/fixtures/{fixture}.json",
                env!("CARGO_MANIFEST_DIR")
            );
            let mut request: Value = serde_json::from_slice(&fs::read(path).unwrap()).unwrap();
            request["cwd"] = json!(project.path());
            request["agent_id"] = json!(agent);
            let result = run_hook_with_input(hook, home, &request.to_string());
            assert_eq!(result.exit_code, exit, "{fixture}");
        }
        let report = Command::new(env!("CARGO_BIN_EXE_codex-harness"))
            .arg("--codex-home")
            .arg(home)
            .args(["telemetry", "summary", "--json"])
            .output()
            .unwrap();
        assert!(report.status.success(), "{report:?}");
        let stats: Value = serde_json::from_slice(&report.stdout).unwrap();
        assert_eq!(stats["by_role"], json!({(role): 4}));
        assert_eq!(stats["blocks_by_role"][role], 2);
        assert_eq!(stats["verification_by_role"][role]["not_applicable"], 1);
    }
}

#[test]
fn opting_out_of_recording_keeps_the_policy() {
    let home = tempfile::tempdir().unwrap();
    fs::write(home.path().join("harness-policy.toml"), POLICY).unwrap();
    let project = tempfile::tempdir().unwrap();
    let mut child = Command::new(env!("CARGO_BIN_EXE_codex-harness"))
        .arg("--codex-home")
        .arg(home.path())
        .args(["hook", "pre-tool-use"])
        .current_dir(project.path())
        .envs([("CODEX_HARNESS_NO_TELEMETRY", "1")])
        .stdin(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(include_bytes!(
            "../../../tests/fixtures/pre_tool_git_add_all.json"
        ))
        .unwrap();
    let result = child.wait_with_output().unwrap();
    assert_eq!(result.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&result.stderr).contains("Stage explicit file paths"));
    assert!(!home.path().join("telemetry").exists());
}

#[test]
fn summary_distinguishes_missing_logs_duplicates_roles_and_time_windows() {
    let dir = tempfile::tempdir().unwrap();
    let home = dir.path();
    let command = |days| {
        Command::new(env!("CARGO_BIN_EXE_codex-harness"))
            .arg("--codex-home")
            .arg(home)
            .args(["telemetry", "summary", "--days", days, "--json"])
            .output()
            .unwrap()
    };
    let report = || {
        let output = command("7");
        assert!(output.status.success(), "{output:?}");
        serde_json::from_slice::<Value>(&output.stdout).unwrap()
    };
    let missing = report();
    assert_eq!(missing["coverage"]["state"], "unavailable");
    assert_eq!(missing["total_events"], 0);
    let telemetry = home.join("telemetry");
    fs::create_dir(&telemetry).unwrap();
    let now = chrono::Utc::now();
    let event = json!({
        "ts": now.to_rfc3339(), "session_id": "fixture-private", "repo": "internal-fixture",
        "branch":"abc", "is_worktree":false, "event":"Stop", "duration_ms":5,
        "decision":"allow", "reason_code":"CLEAN_TREE"
    });
    let mut rows = vec![event.clone(), event.clone()];
    for (role, ms) in [("codex_subagent", 1), ("standalone", 12)] {
        let mut e = event.clone();
        e["role"] = json!(role);
        e["duration_ms"] = json!(ms);
        rows.push(e);
    }
    let mut legacy = event.clone();
    legacy["role"] = json!("retired_role");
    legacy["duration_ms"] = json!(7);
    rows.push(legacy);
    for ts in [
        "invalid".into(),
        (now + chrono::Duration::days(1)).to_rfc3339(),
        (now - chrono::Duration::days(10)).to_rfc3339(),
    ] {
        let mut e = event.clone();
        e["ts"] = json!(ts);
        rows.push(e);
    }
    let mut text = rows
        .iter()
        .map(Value::to_string)
        .collect::<Vec<_>>()
        .join("\n");
    text.push_str("\n{broken\n");
    fs::write(telemetry.join("events-sample.jsonl"), text).unwrap();
    let stats = report();
    assert_eq!(stats["coverage"]["state"], "partial");
    assert_eq!(stats["coverage"]["duplicates"], 1);
    assert_eq!(stats["coverage"]["invalid"], 2);
    assert_eq!(stats["coverage"]["future"], 1);
    assert_eq!(stats["coverage"]["older"], 1);
    assert_eq!(stats["total_events"], 4);
    assert_eq!(
        stats["by_role"],
        json!({"unknown":2,"standalone":1,"codex_subagent":1})
    );
    assert_eq!(stats["verification_outcomes"]["not_run"], 4);
    assert_eq!(stats["duration_ms"]["Stop"]["p50"], 5);
    assert_eq!(stats["duration_ms"]["Stop"]["p90"], 12);
    assert!(!stats.to_string().contains("fixture-private"));
    assert!(!stats.to_string().contains("internal-fixture"));
    fs::write(
        telemetry.join("events-sample.jsonl"),
        rows.last().unwrap().to_string(),
    )
    .unwrap();
    let old = report();
    assert_eq!(old["coverage"]["state"], "unavailable");
    assert_eq!(old["coverage"]["older"], 1);
    assert_eq!(command("4294967295").status.code(), Some(1));
}
