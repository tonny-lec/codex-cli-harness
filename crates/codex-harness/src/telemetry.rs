use crate::policy::Policy;
use crate::redact::redact_text;
use chrono::{DateTime, Duration, Utc};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashSet};
use std::fs::{self, OpenOptions};
use std::io::{BufRead, BufReader, Write};
use std::path::Path;

#[cfg(unix)]
use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct TelemetryEvent {
    pub ts: String,
    pub session_id: String,
    pub repo: String,
    pub branch: String,
    pub is_worktree: bool,
    pub event: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub tool: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub command_head: Option<String>,
    pub decision: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub reason_code: Option<String>,
    pub duration_ms: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub verification: Option<Verification>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, Default)]
pub struct Verification {
    pub outcome: String,
    pub target_id: Option<String>,
    pub revision: Option<String>,
    pub snapshot: Option<String>,
    pub script_id: Option<String>,
    pub changed: Option<bool>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, Default)]
pub struct TelemetrySummary {
    pub days: u32,
    pub total_events: usize,
    pub by_event: BTreeMap<String, usize>,
    pub by_decision: BTreeMap<String, usize>,
    pub pre_tool_blocks: BTreeMap<String, usize>,
    pub rule_beating_hits: BTreeMap<String, usize>,
    #[serde(default)]
    pub post_tool_warnings: BTreeMap<String, usize>,
    #[serde(default)]
    pub stop_reasons: BTreeMap<String, usize>,
    #[serde(default)]
    pub verification_outcomes: BTreeMap<String, usize>,
    pub stop_blocks: usize,
    pub stop_block_reasons: BTreeMap<String, usize>,
    pub permission_requests_by_tool: BTreeMap<String, usize>,
}

#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize, Eq, PartialEq, Ord, PartialOrd)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Role {
    Standalone,
    SolParent,
    SolWorker,
    CodexSubagent,
    #[default]
    #[serde(other)]
    Unknown,
}

#[derive(Serialize, Deserialize)]
struct Entry {
    #[serde(flatten)]
    event: TelemetryEvent,
    #[serde(default)]
    role: Role,
}

fn recording_disabled() -> bool {
    std::env::var_os("CODEX_HARNESS_NO_TELEMETRY").is_some_and(|v| v == "1")
}

/// Append a redacted `TelemetryEvent` as a single JSON line to
/// `<codex_home>/telemetry/events-YYYY-MM.jsonl` (dir 0700, file 0600 on Unix).
pub fn append_event(codex_home: &Path, ev: &TelemetryEvent, policy: &Policy) -> Result<(), String> {
    append_for_role(codex_home, ev, policy, Role::Unknown)
}

pub(crate) fn append_for_role(
    codex_home: &Path,
    ev: &TelemetryEvent,
    policy: &Policy,
    role: Role,
) -> Result<(), String> {
    if recording_disabled() {
        return Ok(());
    }
    let dir = crate::runtime_dir(codex_home, "telemetry")?;

    let regexes = &policy.secrets.regexes;
    let sanitized = TelemetryEvent {
        ts: ev.ts.clone(),
        session_id: redact_text(&ev.session_id, regexes),
        repo: redact_text(&ev.repo, regexes),
        branch: redact_text(&ev.branch, regexes),
        is_worktree: ev.is_worktree,
        event: redact_text(&ev.event, regexes),
        tool: ev.tool.as_deref().map(|s| redact_text(s, regexes)),
        command_head: ev.command_head.as_deref().map(|s| redact_text(s, regexes)),
        decision: redact_text(&ev.decision, regexes),
        reason_code: ev.reason_code.as_deref().map(|s| redact_text(s, regexes)),
        duration_ms: ev.duration_ms,
        verification: ev.verification.clone().map(|mut v| {
            for id in [
                &mut v.target_id,
                &mut v.revision,
                &mut v.snapshot,
                &mut v.script_id,
            ] {
                *id = id
                    .take()
                    .filter(|s| s.bytes().all(|b| b.is_ascii_hexdigit()));
            }
            v.outcome = outcome(ev.reason_code.as_deref().unwrap_or_default(), Some(&v)).into();
            v
        }),
    };

    let month_key = extract_year_month(&sanitized.ts);
    let file_path = dir.join(format!("events-{month_key}.jsonl"));

    let mut line = serde_json::to_string(&Entry {
        event: sanitized,
        role,
    })
    .map_err(|e| format!("failed to serialize telemetry event: {e}"))?;
    line.push('\n');

    if !crate::regular_or_absent(&file_path) {
        return Err("check the telemetry file type and links".into());
    }
    let mut opts = OpenOptions::new();
    opts.create(true).append(true);
    #[cfg(unix)]
    opts.mode(0o600);

    let mut file = opts
        .open(&file_path)
        .map_err(|e| format!("failed to open {}: {e}", file_path.display()))?;

    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        let info = file.metadata().map_err(|e| e.to_string())?;
        if !info.is_file()
            || info.nlink() != 1
            || !file_path
                .symlink_metadata()
                .is_ok_and(|p| (p.dev(), p.ino()) == (info.dev(), info.ino()))
        {
            return Err("telemetry file changed".into());
        }
        if info.permissions().mode() & 0o077 != 0 {
            file.set_permissions(fs::Permissions::from_mode(
                info.permissions().mode() & 0o600,
            ))
            .map_err(|e| e.to_string())?;
        }
    }

    file.write_all(line.as_bytes())
        .map_err(|e| format!("failed to write {}: {e}", file_path.display()))?;
    file.flush()
        .map_err(|e| format!("failed to flush {}: {e}", file_path.display()))?;
    Ok(())
}

// Legacy logs only recorded a reason. An allowed turn alone says nothing about verification.
fn outcome(reason: &str, verification: Option<&Verification>) -> &'static str {
    match verification {
        Some(v) => match v.outcome.as_str() {
            "passed" if reason == "VERIFY_PASSED" && v.changed == Some(false) => "passed",
            "failed" => "failed",
            "not_run" => "not_run",
            "not_applicable" => "not_applicable",
            _ => "unknown",
        },
        None => match reason {
            "VERIFY_PASSED" => "passed",
            "VERIFY_FAILED" | "VERIFY_TIMEOUT" => "failed",
            "NOT_A_GIT_REPO" => "not_applicable",
            "CLEAN_TREE"
            | "NO_VERIFY_CONTRACT"
            | "STOP_GUARD_VIOLATION"
            | "STOP_HOOK_ACTIVE_LOOP_GUARD"
            | "VERIFY_UNCONFIGURED" => "not_run",
            _ => "unknown",
        },
    }
}

#[derive(Default, Serialize)]
struct Coverage {
    state: &'static str,
    files: usize,
    invalid: usize,
    future: usize,
    older: usize,
    duplicates: usize,
    recording_disabled: bool,
}

#[derive(Serialize)]
struct Timings {
    count: usize,
    total: u128,
    p50: u64,
    p90: u64,
}

#[derive(Serialize)]
struct Report {
    #[serde(flatten)]
    totals: TelemetrySummary,
    from_utc: String,
    to_utc: String,
    coverage: Coverage,
    by_role: BTreeMap<Role, usize>,
    blocks_by_role: BTreeMap<Role, usize>,
    events_by_role: BTreeMap<Role, BTreeMap<String, usize>>,
    verification_by_role: BTreeMap<Role, BTreeMap<String, usize>>,
    duration_ms: BTreeMap<String, Timings>,
}

/// Keep the public totals API. The command also reports coverage and role breakdowns.
pub fn summarize(codex_home: &Path, days: u32) -> Result<TelemetrySummary, String> {
    report(codex_home, days).map(|r| r.totals)
}

fn report(codex_home: &Path, days: u32) -> Result<Report, String> {
    let dir = codex_home.join("telemetry");
    let end = Utc::now();
    let cutoff = Duration::try_days(i64::from(days))
        .and_then(|span| end.checked_sub_signed(span))
        .ok_or_else(|| "days outside the supported date range".to_string())?;
    let mut result = Report {
        totals: TelemetrySummary {
            days,
            ..Default::default()
        },
        from_utc: cutoff.to_rfc3339(),
        to_utc: end.to_rfc3339(),
        coverage: Coverage {
            state: "unavailable",
            recording_disabled: recording_disabled(),
            ..Default::default()
        },
        by_role: BTreeMap::new(),
        blocks_by_role: BTreeMap::new(),
        events_by_role: BTreeMap::new(),
        verification_by_role: BTreeMap::new(),
        duration_ms: BTreeMap::new(),
    };
    if !dir.try_exists().map_err(|e| e.to_string())? {
        return Ok(result);
    }
    let summary = &mut result.totals;
    let coverage = &mut result.coverage;
    let mut seen = HashSet::new();
    let mut durations = BTreeMap::<String, Vec<u64>>::new();
    let entries =
        fs::read_dir(&dir).map_err(|e| format!("failed to read {}: {e}", dir.display()))?;

    let mut files = Vec::new();
    for entry in entries {
        let entry = entry.map_err(|e| e.to_string())?;
        let path = entry.path();
        if let Some(name) = path.file_name().and_then(|n| n.to_str()) {
            if name.starts_with("events-") && name.ends_with(".jsonl") {
                if entry.file_type().map_err(|e| e.to_string())?.is_file() {
                    files.push(path);
                } else {
                    coverage.invalid += 1;
                }
            }
        }
    }
    files.sort();

    for path in files {
        let file =
            fs::File::open(&path).map_err(|e| format!("failed to open {}: {e}", path.display()))?;
        let reader = BufReader::new(file);
        coverage.files += 1;
        for line in reader.split(b'\n') {
            let line = line.map_err(|e| e.to_string())?;
            if line.iter().all(u8::is_ascii_whitespace) {
                continue;
            }
            let Ok(entry) = serde_json::from_slice::<Entry>(&line) else {
                coverage.invalid += 1;
                continue;
            };
            let Ok(parsed_ts) = DateTime::parse_from_rfc3339(&entry.event.ts) else {
                coverage.invalid += 1;
                continue;
            };
            if parsed_ts < cutoff {
                coverage.older += 1;
                continue;
            }
            if parsed_ts > end {
                coverage.future += 1;
                continue;
            }
            // Legacy events have no ID. Only collapse fully matching records, including timestamp.
            if !seen.insert(serde_json::to_vec(&entry).map_err(|e| e.to_string())?) {
                coverage.duplicates += 1;
                continue;
            }
            let Entry { event: ev, role } = entry;
            *result.by_role.entry(role).or_default() += 1;
            if ev.decision == "block" {
                *result.blocks_by_role.entry(role).or_default() += 1;
            }
            *result
                .events_by_role
                .entry(role)
                .or_default()
                .entry(ev.event.clone())
                .or_default() += 1;
            durations
                .entry(ev.event.clone())
                .or_default()
                .push(ev.duration_ms);

            summary.total_events += 1;
            *summary.by_event.entry(ev.event.clone()).or_insert(0) += 1;
            *summary.by_decision.entry(ev.decision.clone()).or_insert(0) += 1;

            if ev.event == "PreToolUse" && ev.decision == "block" {
                let code = ev
                    .reason_code
                    .clone()
                    .unwrap_or_else(|| "UNSPECIFIED".to_string());
                *summary.pre_tool_blocks.entry(code).or_insert(0) += 1;
            }

            if ev.event == "PostToolUse" && ev.decision != "allow" {
                let code = ev.reason_code.unwrap_or(ev.decision);
                let counts = if code.starts_with("RULE_BEATING:") {
                    &mut summary.rule_beating_hits
                } else {
                    &mut summary.post_tool_warnings
                };
                *counts.entry(code).or_default() += 1;
                continue;
            }

            if ev.event == "Stop" {
                let code = ev.reason_code.unwrap_or_else(|| "UNSPECIFIED".into());
                let verification = outcome(&code, ev.verification.as_ref());
                *result
                    .verification_by_role
                    .entry(role)
                    .or_default()
                    .entry(verification.into())
                    .or_default() += 1;
                *summary
                    .verification_outcomes
                    .entry(verification.into())
                    .or_default() += 1;
                *summary.stop_reasons.entry(code.clone()).or_default() += 1;
                if ev.decision == "block" {
                    summary.stop_blocks += 1;
                    *summary.stop_block_reasons.entry(code).or_default() += 1;
                }
            }

            if ev.event == "PermissionRequest" {
                let tool = ev.tool.clone().unwrap_or_else(|| "unknown".to_string());
                *summary.permission_requests_by_tool.entry(tool).or_insert(0) += 1;
            }
        }
    }

    coverage.state = if summary.total_events == 0 {
        "unavailable"
    } else if coverage.invalid + coverage.future > 0 || coverage.recording_disabled {
        "partial"
    } else {
        "observed"
    };
    for (name, mut samples) in durations {
        samples.sort_unstable();
        let count = samples.len();
        result.duration_ms.insert(
            name,
            Timings {
                count,
                total: samples.iter().map(|&n| u128::from(n)).sum(),
                p50: samples[count.div_ceil(2) - 1],
                p90: samples[(count * 9).div_ceil(10) - 1],
            },
        );
    }
    Ok(result)
}

pub fn cmd_summary(codex_home: &Path, days: u32, json: bool) -> i32 {
    match report(codex_home, days) {
        Ok(report) => {
            if json {
                match serde_json::to_string_pretty(&report) {
                    Ok(out) => println!("{out}"),
                    Err(e) => {
                        eprintln!("codex-harness telemetry summary: failed to serialize JSON: {e}");
                        return 1;
                    }
                }
            } else {
                let summary = &report.totals;
                println!(
                    "UTC {} … {} ({})",
                    report.from_utc, report.to_utc, report.coverage.state
                );
                if report.coverage.state == "unavailable" {
                    println!("No valid telemetry in this window.");
                    println!(
                        "Invalid {}  Future {}  Older {}",
                        report.coverage.invalid, report.coverage.future, report.coverage.older
                    );
                    return 0;
                }
                println!(
                    "Invalid {}  Future {}  Duplicates {}",
                    report.coverage.invalid, report.coverage.future, report.coverage.duplicates
                );
                for (role, count) in report.by_role {
                    println!("{role:?} {count}");
                }
                for (event, t) in report.duration_ms {
                    println!("{event} (ms)  n={} p50={} p90={}", t.count, t.p50, t.p90);
                }
                println!(
                    "Telemetry summary (last {} days): {} total events",
                    summary.days, summary.total_events
                );
                for (label, counts) in [
                    ("By event", &summary.by_event),
                    ("By decision", &summary.by_decision),
                    ("PreToolUse blocks", &summary.pre_tool_blocks),
                    ("PostToolUse rule-beating", &summary.rule_beating_hits),
                    ("PostToolUse other warnings", &summary.post_tool_warnings),
                    ("All Stop reasons", &summary.stop_reasons),
                    ("Verification outcomes", &summary.verification_outcomes),
                    (
                        "PermissionRequest by tool",
                        &summary.permission_requests_by_tool,
                    ),
                ] {
                    if !counts.is_empty() {
                        println!("{label}:");
                        for (k, v) in counts {
                            println!("  {k}: {v}");
                        }
                    }
                }
                if summary.stop_blocks > 0 {
                    println!("Stop gate blocks: {}", summary.stop_blocks);
                    for (k, v) in &summary.stop_block_reasons {
                        println!("  {k}: {v}");
                    }
                }
            }
            0
        }
        Err(e) => {
            eprintln!("codex-harness telemetry summary: {e}");
            1
        }
    }
}

fn extract_year_month(ts: &str) -> String {
    if let Some(prefix) = ts.get(..7) {
        let bytes = prefix.as_bytes();
        if bytes[4] == b'-'
            && bytes[..4].iter().all(|b| b.is_ascii_digit())
            && bytes[5..7].iter().all(|b| b.is_ascii_digit())
        {
            return prefix.to_string();
        }
    }
    Utc::now().format("%Y-%m").to_string()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;
    use tempfile::TempDir;

    fn test_policy() -> Policy {
        Policy::parse_and_validate(
            r#"
version = 1
[stop_gate]
max_blocks_per_turn = 3
verify_timeout_secs = 120
require_git_dirty_to_verify = true
[post_tool]
timeout_ms = 800
run_targeted_formatter = true
[protected_paths]
blocked_globs = ["**/.env"]
[git_guard]
protected_branches = ["main"]
forbid_commit_on_protected_branch = true
forbid_add_all = true
forbid_no_verify = true
[rule_beating]
patterns = ["@ts-ignore"]
[secrets]
regexes = ["sk-[A-Za-z0-9]{20,}"]
"#,
            &PathBuf::from("test.toml"),
        )
        .unwrap()
    }

    #[test]
    fn mixed_events_separate_turn_decisions_from_verification() {
        let dir = TempDir::new().unwrap();
        let policy = test_policy();
        let mut event = TelemetryEvent {
            ts: Utc::now().to_rfc3339(),
            session_id: "fixture".into(),
            repo: "fixture".into(),
            branch: "test".into(),
            is_worktree: false,
            event: "Stop".into(),
            tool: None,
            command_head: None,
            decision: "allow".into(),
            reason_code: None,
            duration_ms: 0,
            verification: None,
        };
        for (decision, reason, outcome) in [
            ("allow", "VERIFY_PASSED", None),
            ("allow", "CLEAN_TREE", None),
            ("allow", "NOT_A_GIT_REPO", None),
            ("warn", "STOP_HOOK_ACTIVE_LOOP_GUARD", None),
            ("warn", "STOP_MAX_BLOCKS_REACHED", None),
            ("block", "", None),
            ("warn", "STOP_MAX_BLOCKS_REACHED", Some("failed")),
            ("warn", "VERIFY_UNCONFIGURED", Some("not_run")),
            ("allow", "VERIFY_PASSED", Some("passed")),
            ("allow", "NO_VERIFY_CONTRACT", Some("passed")),
            ("allow", "VERIFY_PASSED", Some("stale")),
        ] {
            event.decision = decision.into();
            event.reason_code = (!reason.is_empty()).then(|| reason.into());
            event.verification = outcome.map(|s| Verification {
                outcome: if s == "stale" { "passed" } else { s }.into(),
                target_id: Some("f00d".into()),
                revision: Some("private-name".into()),
                changed: Some(s == "stale"),
                ..Default::default()
            });
            append_event(dir.path(), &event, &policy).unwrap();
        }
        event.event = "PostToolUse".into();
        event.decision = "warn".into();
        event.verification = None;
        for reason in ["POLICY_LOAD_FAILED", "RULE_BEATING:fixture"] {
            event.reason_code = Some(reason.into());
            append_event(dir.path(), &event, &policy).unwrap();
        }
        let file = fs::read_dir(dir.path().join("telemetry"))
            .unwrap()
            .next()
            .unwrap()
            .unwrap();
        let text = fs::read_to_string(file.path()).unwrap();
        assert!(!text.contains("private-name"));
        assert!(text.contains("f00d"));

        let summary = summarize(dir.path(), 30).unwrap();
        assert_eq!(summary.stop_reasons.values().sum::<usize>(), 11);
        assert_eq!(summary.stop_reasons["STOP_MAX_BLOCKS_REACHED"], 2);
        assert_eq!(summary.stop_block_reasons["UNSPECIFIED"], 1);
        assert_eq!(
            summary.verification_outcomes,
            BTreeMap::from([
                ("passed".into(), 2),
                ("not_run".into(), 3),
                ("not_applicable".into(), 1),
                ("failed".into(), 1),
                ("unknown".into(), 4),
            ])
        );
        assert_eq!(summary.rule_beating_hits.len(), 1);
        assert_eq!(summary.rule_beating_hits["RULE_BEATING:fixture"], 1);
        assert_eq!(summary.post_tool_warnings["POLICY_LOAD_FAILED"], 1);
    }

    #[test]
    fn append_redacts_secrets_and_summarizes_recent_events() {
        let dir = TempDir::new().unwrap();
        let policy = test_policy();
        let now = Utc::now();
        let month_file = format!("events-{}.jsonl", now.format("%Y-%m"));

        let ev1 = TelemetryEvent {
            ts: now.to_rfc3339(),
            session_id: "sess_1".to_string(),
            repo: "demo".to_string(),
            branch: "main".to_string(),
            is_worktree: false,
            event: "PreToolUse".to_string(),
            tool: Some("Bash".to_string()),
            command_head: Some("echo sk-AbCdEfGhIjKlMnOpQrStUvWx".to_string()),
            decision: "block".to_string(),
            reason_code: Some("PROTECTED_BRANCH_COMMIT".to_string()),
            verification: None,
            duration_ms: 3,
        };
        let ev2 = TelemetryEvent {
            ts: now.to_rfc3339(),
            session_id: "sess_1".to_string(),
            repo: "demo".to_string(),
            branch: "feat/x".to_string(),
            is_worktree: true,
            event: "Stop".to_string(),
            tool: None,
            command_head: None,
            decision: "block".to_string(),
            reason_code: Some("VERIFY_FAILED".to_string()),
            verification: None,
            duration_ms: 450,
        };
        let old_ev = TelemetryEvent {
            ts: (now - Duration::days(60)).to_rfc3339(),
            session_id: "sess_old".to_string(),
            repo: "demo".to_string(),
            branch: "feat/old".to_string(),
            is_worktree: false,
            event: "PreToolUse".to_string(),
            tool: Some("Bash".to_string()),
            command_head: Some("git add -A".to_string()),
            decision: "block".to_string(),
            reason_code: Some("GIT_ADD_ALL".to_string()),
            verification: None,
            duration_ms: 2,
        };

        append_event(dir.path(), &ev1, &policy).unwrap();
        append_event(dir.path(), &ev2, &policy).unwrap();
        append_event(dir.path(), &old_ev, &policy).unwrap();

        let content = fs::read_to_string(dir.path().join("telemetry").join(&month_file)).unwrap();
        assert!(!content.contains("sk-AbCdEfGhIjKlMnOpQrStUvWx"));
        assert!(content.contains("[REDACTED]"));

        #[cfg(unix)]
        {
            let mode = fs::metadata(dir.path().join("telemetry").join(&month_file))
                .unwrap()
                .permissions()
                .mode()
                & 0o777;
            assert_eq!(mode, 0o600);
        }

        let summary = summarize(dir.path(), 30).unwrap();
        assert_eq!(summary.total_events, 2);
        assert_eq!(
            summary.pre_tool_blocks.get("PROTECTED_BRANCH_COMMIT"),
            Some(&1)
        );
        assert_eq!(summary.stop_blocks, 1);
    }
}
