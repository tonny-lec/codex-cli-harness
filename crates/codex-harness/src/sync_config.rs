use std::fs;
use std::path::{Path, PathBuf};
use toml::{Table, Value};

#[cfg(unix)]
use std::os::unix::fs::PermissionsExt;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SyncReport {
    pub target: PathBuf,
    pub changed: bool,
    pub replaced_symlink: bool,
    pub merged_toml: String,
}

/// Recursively merge `base` TOML table into `target`.
/// Nested tables merge recursively; scalar/array keys in `base` overwrite `target`;
/// runtime-only keys already in `target` are preserved verbatim.
pub fn merge_toml_tables(target: &mut Table, base: &Table) {
    for (key, base_val) in base {
        match (target.get_mut(key), base_val) {
            (Some(Value::Table(target_tbl)), Value::Table(base_tbl)) => {
                merge_toml_tables(target_tbl, base_tbl);
            }
            _ => {
                target.insert(key.clone(), base_val.clone());
            }
        }
    }
}

/// Return true if every key and nested table entry in `base` matches `target`.
pub fn check_base_applied(target: &Table, base: &Table) -> bool {
    for (key, base_val) in base {
        let Some(target_val) = target.get(key) else {
            return false;
        };
        match (target_val, base_val) {
            (Value::Table(target_tbl), Value::Table(base_tbl)) => {
                if !check_base_applied(target_tbl, base_tbl) {
                    return false;
                }
            }
            _ => {
                if target_val != base_val {
                    return false;
                }
            }
        }
    }
    true
}

/// Merge declarative `base_path` TOML into `target_path` without clobbering runtime keys,
/// atomically replacing any pre-existing readable symlink at `target_path` with a regular file.
///
/// Note: re-serializing via `toml::to_string_pretty` preserves the leading `#:schema` directive
/// line from `base_path` and drops inline TOML comments; callers (`scripts/install.sh`) back up
/// pre-existing `config.toml` before rewriting.
pub fn sync_config(
    base_path: &Path,
    target_path: &Path,
    dry_run: bool,
    check_only: bool,
) -> Result<SyncReport, String> {
    let base_raw = fs::read_to_string(base_path)
        .map_err(|e| format!("failed to read base config {}: {e}", base_path.display()))?;
    let base_table: Table = toml::from_str(&base_raw)
        .map_err(|e| format!("invalid TOML in base config {}: {e}", base_path.display()))?;

    let schema_line = extract_schema_line(&base_raw);

    let replaced_symlink = fs::symlink_metadata(target_path)
        .map(|m| m.file_type().is_symlink())
        .unwrap_or(false);

    let (mut target_table, target_existed, existing_mode) = if target_path.exists() {
        let raw = fs::read_to_string(target_path).map_err(|e| {
            format!(
                "failed to read target config {}: {e}",
                target_path.display()
            )
        })?;
        let tbl: Table = if raw.trim().is_empty() {
            Table::new()
        } else {
            toml::from_str(&raw).map_err(|e| {
                format!(
                    "invalid TOML in target config {}: {e}",
                    target_path.display()
                )
            })?
        };
        let mode = existing_regular_file_mode(target_path, replaced_symlink);
        (tbl, true, mode)
    } else if replaced_symlink {
        return Err(format!(
            "target config {} is a broken symlink; remove or repair it before syncing",
            target_path.display()
        ));
    } else {
        (Table::new(), false, None)
    };

    let already_applied =
        target_existed && !replaced_symlink && check_base_applied(&target_table, &base_table);

    merge_toml_tables(&mut target_table, &base_table);
    let body = toml::to_string_pretty(&target_table)
        .map_err(|e| format!("failed to serialize merged TOML: {e}"))?;
    let merged_toml = match schema_line {
        Some(line) => format!("{line}\n\n{body}"),
        None => body,
    };

    if check_only || dry_run || already_applied {
        return Ok(SyncReport {
            target: target_path.to_path_buf(),
            changed: !already_applied,
            replaced_symlink,
            merged_toml,
        });
    }

    write_atomic_regular_file(target_path, &merged_toml, existing_mode)?;

    Ok(SyncReport {
        target: target_path.to_path_buf(),
        changed: true,
        replaced_symlink,
        merged_toml,
    })
}

fn extract_schema_line(raw: &str) -> Option<String> {
    raw.lines()
        .map(str::trim)
        .find(|l| !l.is_empty())
        .filter(|l| l.starts_with("#:schema "))
        .map(ToString::to_string)
}

#[cfg(unix)]
fn existing_regular_file_mode(target_path: &Path, is_symlink: bool) -> Option<u32> {
    if is_symlink {
        return None;
    }
    fs::metadata(target_path)
        .ok()
        .map(|m| m.permissions().mode() & 0o777)
}

#[cfg(not(unix))]
fn existing_regular_file_mode(_target_path: &Path, _is_symlink: bool) -> Option<u32> {
    None
}

fn write_atomic_regular_file(
    target_path: &Path,
    content: &str,
    existing_mode: Option<u32>,
) -> Result<(), String> {
    let parent = target_path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent)
        .map_err(|e| format!("failed to create directory {}: {e}", parent.display()))?;

    let tmp_name = format!(
        ".{}.tmp.{}.{}",
        target_path
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("config.toml"),
        std::process::id(),
        chrono::Utc::now().timestamp_micros()
    );
    let tmp_path = parent.join(tmp_name);

    use std::io::Write;
    let mut options = fs::OpenOptions::new();
    options.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o600);
    let mut file = options
        .open(&tmp_path)
        .map_err(|e| format!("failed to create temporary config: {e}"))?;
    if let Err(e) = file.write_all(content.as_bytes()) {
        let _ = fs::remove_file(&tmp_path);
        return Err(format!("failed to write temporary config: {e}"));
    }

    #[cfg(unix)]
    {
        let mode = existing_mode.unwrap_or(0o600);
        if let Err(e) = file.set_permissions(fs::Permissions::from_mode(mode)) {
            let _ = fs::remove_file(&tmp_path);
            return Err(format!(
                "failed to set permissions on {}: {e}",
                tmp_path.display()
            ));
        }
    }
    #[cfg(not(unix))]
    let _ = existing_mode;

    if let Err(e) = fs::rename(&tmp_path, target_path) {
        let _ = fs::remove_file(&tmp_path);
        return Err(format!("failed to replace {}: {e}", target_path.display()));
    }

    Ok(())
}

pub fn cmd_sync_config(
    codex_home: &Path,
    base: &Path,
    target: Option<&Path>,
    dry_run: bool,
    check: bool,
) -> i32 {
    let default_target = codex_home.join("config.toml");
    let target_path = target.unwrap_or(&default_target);

    match sync_config(base, target_path, dry_run, check) {
        Ok(report) => {
            if check {
                if report.changed {
                    eprintln!(
                        "codex-harness sync-config: drift detected between {} and {}",
                        base.display(),
                        report.target.display()
                    );
                    return 1;
                }
                println!(
                    "codex-harness sync-config: {} is in sync with {}",
                    report.target.display(),
                    base.display()
                );
                return 0;
            }

            if dry_run {
                print!("{}", report.merged_toml);
                return 0;
            }

            if report.replaced_symlink {
                println!(
                    "codex-harness sync-config: replaced symlink with regular file at {}",
                    report.target.display()
                );
            } else if report.changed {
                println!(
                    "codex-harness sync-config: updated {}",
                    report.target.display()
                );
            } else {
                println!(
                    "codex-harness sync-config: {} already up to date",
                    report.target.display()
                );
            }
            0
        }
        Err(e) => {
            eprintln!("codex-harness sync-config: {e}");
            1
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    fn sample_base() -> &'static str {
        r#"#:schema https://developers.openai.com/codex/config-schema.json

model = "gpt-6.3-astra"
model_reasoning_effort = "high"
sandbox_mode = "workspace-write"
approval_policy = "on-request"

[features]
hooks = true
multi_agent_v2 = true

[agents.explorer]
description = "Explorer"
config_file = "agents/explorer.toml"
"#
    }

    #[cfg(unix)]
    #[test]
    fn stale_config_staging_file_is_never_reused() {
        let dir = TempDir::new().unwrap();
        let target = dir.path().join("config.toml");
        let other = dir.path().join("preserve");
        fs::write(&other, "unchanged").unwrap();
        let stale = dir
            .path()
            .join(format!(".config.toml.tmp.{}", std::process::id()));
        std::os::unix::fs::symlink(&other, &stale).unwrap();
        write_atomic_regular_file(&target, "updated", None).unwrap();
        assert_eq!(fs::read_to_string(&other).unwrap(), "unchanged");
        assert_eq!(fs::read_to_string(&target).unwrap(), "updated");
        assert!(!target.is_symlink());
        assert!(stale.is_symlink());
    }

    #[test]
    fn creates_fresh_config_preserving_schema_header() {
        let dir = TempDir::new().unwrap();
        let base = dir.path().join("config.base.toml");
        let target = dir.path().join("config.toml");
        fs::write(&base, sample_base()).unwrap();

        let report = sync_config(&base, &target, false, false).unwrap();
        assert!(report.changed);
        assert!(!report.replaced_symlink);
        assert!(target.is_file());
        let written = fs::read_to_string(&target).unwrap();
        assert!(
            written.starts_with("#:schema https://developers.openai.com/codex/config-schema.json")
        );
        let parsed: Table = toml::from_str(&written).unwrap();
        assert_eq!(
            parsed.get("model").and_then(|v| v.as_str()),
            Some("gpt-6.3-astra")
        );

        let check_report = sync_config(&base, &target, false, true).unwrap();
        assert!(!check_report.changed);
    }

    #[test]
    fn preserves_runtime_sections_and_deep_merges_features() {
        let dir = TempDir::new().unwrap();
        let base = dir.path().join("config.base.toml");
        let target = dir.path().join("config.toml");
        fs::write(&base, sample_base()).unwrap();

        let existing = r#"model = "gpt-6.2-astra"
notify = ["/usr/bin/notify", "turn-ended"]

[features]
hooks = false
custom_beta = true

[desktop]
conversationDetailMode = "STEPS_COMMANDS"

[tui]
screen_reader_detection_done = true

[projects."/tmp/my-repo"]
trust_level = "trusted"

[plugins."browser@openai-bundled"]
enabled = true

[mcp_servers.node_repl]
command = "/bin/echo"

[hooks.state."/Users/test/.codex/hooks.json:stop:0:0"]
trusted_hash = "sha256:abc"
enabled = true

[[skills.config]]
path = "/tmp/custom/SKILL.md"
enabled = false
"#;
        fs::write(&target, existing).unwrap();

        let report = sync_config(&base, &target, false, false).unwrap();
        assert!(report.changed);

        let merged: Table = toml::from_str(&fs::read_to_string(&target).unwrap()).unwrap();
        assert_eq!(
            merged.get("model").and_then(|v| v.as_str()),
            Some("gpt-6.3-astra")
        );
        assert!(merged.get("notify").is_some());
        assert!(merged.get("desktop").is_some());
        assert!(merged.get("tui").is_some());
        assert!(merged.get("projects").is_some());
        assert!(merged.get("plugins").is_some());
        assert!(merged.get("mcp_servers").is_some());
        assert!(merged.get("hooks").is_some());
        assert!(merged.get("skills").is_some());

        let features = merged.get("features").and_then(|v| v.as_table()).unwrap();
        assert_eq!(features.get("hooks").and_then(|v| v.as_bool()), Some(true));
        assert_eq!(
            features.get("multi_agent_v2").and_then(|v| v.as_bool()),
            Some(true)
        );
        assert_eq!(
            features.get("custom_beta").and_then(|v| v.as_bool()),
            Some(true)
        );
    }

    #[test]
    fn replaces_symlink_atomically_without_modifying_old_target() {
        #[cfg(unix)]
        {
            let dir = TempDir::new().unwrap();
            let base = dir.path().join("config.base.toml");
            let old_target = dir.path().join("repo_config.toml");
            let target_link = dir.path().join("config.toml");

            let old_content =
                "model = \"gpt-6.2-astra\"\n[tui]\nscreen_reader_detection_done = true\n";
            fs::write(&base, sample_base()).unwrap();
            fs::write(&old_target, old_content).unwrap();
            std::os::unix::fs::symlink(&old_target, &target_link).unwrap();

            let check_before = sync_config(&base, &target_link, false, true).unwrap();
            assert!(check_before.changed);
            assert!(check_before.replaced_symlink);

            let report = sync_config(&base, &target_link, false, false).unwrap();
            assert!(report.changed);
            assert!(report.replaced_symlink);

            let meta = fs::symlink_metadata(&target_link).unwrap();
            assert!(
                !meta.file_type().is_symlink(),
                "config.toml must become a regular file"
            );
            assert!(meta.is_file());

            // Old symlink source remains untouched
            assert_eq!(fs::read_to_string(&old_target).unwrap(), old_content);

            let merged: Table = toml::from_str(&fs::read_to_string(&target_link).unwrap()).unwrap();
            assert_eq!(
                merged.get("model").and_then(|v| v.as_str()),
                Some("gpt-6.3-astra")
            );
            assert!(merged.get("tui").is_some());
        }
    }

    #[test]
    fn check_detects_drift_and_rejects_corrupted_target() {
        let dir = TempDir::new().unwrap();
        let base = dir.path().join("config.base.toml");
        let target = dir.path().join("config.toml");
        fs::write(&base, sample_base()).unwrap();

        fs::write(&target, "model = \"gpt-6.2-astra\"\n").unwrap();
        let drift = sync_config(&base, &target, false, true).unwrap();
        assert!(drift.changed);

        fs::write(&target, "broken = [toml\n").unwrap();
        assert!(sync_config(&base, &target, false, false).is_err());
    }
}
