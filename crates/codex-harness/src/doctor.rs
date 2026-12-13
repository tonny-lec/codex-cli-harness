use crate::notify;
use crate::validate::{find_executable_in_path, is_executable};
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

#[cfg(unix)]
use std::os::unix::fs::PermissionsExt;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct DoctorCheck {
    pub name: String,
    pub passed: bool,
    pub advisory: bool,
    pub detail: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct DoctorReport {
    pub ok: bool,
    pub checks: Vec<DoctorCheck>,
}

pub fn run_doctor(codex_home: &Path, notify_test: bool) -> DoctorReport {
    let mut checks = vec![
        // 1. codex --version
        check_codex_version(),
        // 2. Symlink health inside codex_home & config.toml must not be a symlink
        check_symlink_health(codex_home),
        check_config_not_symlink(codex_home),
        // 3. ~/.local/bin/codex-harness executable
        check_harness_binary(),
        // 4. Required CLIs: git, jq, rg (including Codex bundled rg)
        check_required_cli("git"),
        check_required_cli("jq"),
        check_rg_cli(codex_home),
        // 5. Advisory CLIs: fd, gh
        check_advisory_cli("fd"),
        check_advisory_cli("gh"),
        // 6. state/ and telemetry/ directory permissions
        check_private_dir(codex_home, "state"),
        check_private_dir(codex_home, "telemetry"),
    ];

    // 7. Optional live OS notification test
    if notify_test {
        let sent = notify::send_notification(
            "codex-harness doctor",
            "OS notification delivery check succeeded",
        );
        checks.push(DoctorCheck {
            name: "notify-test".to_string(),
            passed: sent,
            advisory: !sent,
            detail: if sent {
                "OS notification sent".to_string()
            } else {
                "notification tool unavailable or failed (headless/unsupported env)".to_string()
            },
        });
    }

    let ok = checks.iter().all(|c| c.passed || c.advisory);
    DoctorReport { ok, checks }
}

fn check_codex_version() -> DoctorCheck {
    match Command::new("codex").arg("--version").output() {
        Ok(out) if out.status.success() => {
            let ver = String::from_utf8_lossy(&out.stdout).trim().to_string();
            DoctorCheck {
                name: "codex-cli".to_string(),
                passed: true,
                advisory: false,
                detail: ver,
            }
        }
        Ok(out) => DoctorCheck {
            name: "codex-cli".to_string(),
            passed: false,
            advisory: false,
            detail: format!(
                "`codex --version` exited with {}: {}",
                out.status.code().unwrap_or(1),
                String::from_utf8_lossy(&out.stderr).trim()
            ),
        },
        Err(e) => DoctorCheck {
            name: "codex-cli".to_string(),
            passed: false,
            advisory: false,
            detail: format!("`codex` not executable: {e}"),
        },
    }
}

fn check_symlink_health(codex_home: &Path) -> DoctorCheck {
    if !codex_home.exists() {
        return DoctorCheck {
            name: "symlinks".to_string(),
            passed: false,
            advisory: false,
            detail: format!("{} does not exist", codex_home.display()),
        };
    }

    let mut broken = Vec::new();
    let mut inspected = 0usize;

    let top_entries = match fs::read_dir(codex_home) {
        Ok(e) => e,
        Err(e) => {
            return DoctorCheck {
                name: "symlinks".to_string(),
                passed: false,
                advisory: false,
                detail: format!("failed to read {}: {e}", codex_home.display()),
            };
        }
    };

    for entry in top_entries.flatten() {
        let p = entry.path();
        check_symlink_entry(&p, &mut inspected, &mut broken);
    }

    for sub in ["rules", "agents", "skills"] {
        let sub_dir = codex_home.join(sub);
        if let Ok(entries) = fs::read_dir(&sub_dir) {
            for entry in entries.flatten() {
                let p = entry.path();
                if p.file_name()
                    .and_then(|n| n.to_str())
                    .map(|s| s.starts_with('.'))
                    .unwrap_or(false)
                {
                    continue;
                }
                check_symlink_entry(&p, &mut inspected, &mut broken);
            }
        }
    }

    if broken.is_empty() {
        DoctorCheck {
            name: "symlinks".to_string(),
            passed: true,
            advisory: false,
            detail: format!(
                "all {inspected} symlink(s) in {} resolve cleanly",
                codex_home.display()
            ),
        }
    } else {
        DoctorCheck {
            name: "symlinks".to_string(),
            passed: false,
            advisory: false,
            detail: format!("broken symlink(s): {}", broken.join(", ")),
        }
    }
}

fn check_symlink_entry(path: &Path, inspected: &mut usize, broken: &mut Vec<String>) {
    let Ok(meta) = fs::symlink_metadata(path) else {
        return;
    };
    if meta.file_type().is_symlink() {
        *inspected += 1;
        if !path.exists() {
            broken.push(path.display().to_string());
        }
    }
}

fn check_config_not_symlink(codex_home: &Path) -> DoctorCheck {
    let path = codex_home.join("config.toml");
    match fs::symlink_metadata(&path) {
        Ok(meta) => {
            if meta.file_type().is_symlink() {
                DoctorCheck {
                    name: "config.toml".to_string(),
                    passed: false,
                    advisory: false,
                    detail: format!(
                        "{} is a symlink (causes git drift); run `codex-harness sync-config --base <repo>/codex/config.base.toml` or `scripts/install.sh`",
                        path.display()
                    ),
                }
            } else if meta.is_file() {
                DoctorCheck {
                    name: "config.toml".to_string(),
                    passed: true,
                    advisory: false,
                    detail: format!("regular file at {}", path.display()),
                }
            } else {
                DoctorCheck {
                    name: "config.toml".to_string(),
                    passed: false,
                    advisory: false,
                    detail: format!("{} is not a regular file", path.display()),
                }
            }
        }
        Err(_) => DoctorCheck {
            name: "config.toml".to_string(),
            passed: false,
            advisory: false,
            detail: format!(
                "{} missing; run `codex-harness sync-config --base <repo>/codex/config.base.toml` or `scripts/install.sh`",
                path.display()
            ),
        },
    }
}

fn check_harness_binary() -> DoctorCheck {
    let Some(home) = dirs::home_dir() else {
        return DoctorCheck {
            name: "codex-harness-bin".to_string(),
            passed: false,
            advisory: false,
            detail: "cannot resolve home directory".to_string(),
        };
    };
    let bin_path = home.join(".local/bin/codex-harness");
    if !bin_path.exists() {
        return DoctorCheck {
            name: "codex-harness-bin".to_string(),
            passed: false,
            advisory: false,
            detail: format!("missing binary at {}", bin_path.display()),
        };
    }
    if !is_executable(&bin_path) {
        return DoctorCheck {
            name: "codex-harness-bin".to_string(),
            passed: false,
            advisory: false,
            detail: format!("{} is not executable", bin_path.display()),
        };
    }
    DoctorCheck {
        name: "codex-harness-bin".to_string(),
        passed: true,
        advisory: false,
        detail: format!("executable at {}", bin_path.display()),
    }
}

fn check_required_cli(name: &str) -> DoctorCheck {
    match find_executable_in_path(name) {
        Some(path) => DoctorCheck {
            name: format!("cli:{name}"),
            passed: true,
            advisory: false,
            detail: path.display().to_string(),
        },
        None => DoctorCheck {
            name: format!("cli:{name}"),
            passed: false,
            advisory: false,
            detail: format!("required CLI '{name}' not found in PATH"),
        },
    }
}

fn check_rg_cli(codex_home: &Path) -> DoctorCheck {
    if let Some(path) = find_executable_in_path("rg") {
        return DoctorCheck {
            name: "cli:rg".to_string(),
            passed: true,
            advisory: false,
            detail: path.display().to_string(),
        };
    }

    if let Some(bundled) = find_codex_bundled_rg(codex_home) {
        return DoctorCheck {
            name: "cli:rg".to_string(),
            passed: true,
            advisory: false,
            detail: format!("bundled at {}", bundled.display()),
        };
    }

    DoctorCheck {
        name: "cli:rg".to_string(),
        passed: false,
        advisory: false,
        detail: "required CLI 'rg' not found in PATH or Codex bundled package".to_string(),
    }
}

fn find_codex_bundled_rg(codex_home: &Path) -> Option<PathBuf> {
    let direct = codex_home.join("packages/standalone/current/codex-path/rg");
    if is_executable(&direct) {
        return Some(direct);
    }

    if let Some(codex_bin) = find_executable_in_path("codex") {
        if let Ok(resolved) = fs::canonicalize(&codex_bin) {
            if let Some(pkg_root) = resolved.parent().and_then(|p| p.parent()) {
                let candidate = pkg_root.join("codex-path/rg");
                if is_executable(&candidate) {
                    return Some(candidate);
                }
            }
        }
    }

    None
}

fn check_advisory_cli(name: &str) -> DoctorCheck {
    match find_executable_in_path(name) {
        Some(path) => DoctorCheck {
            name: format!("cli:{name}"),
            passed: true,
            advisory: true,
            detail: path.display().to_string(),
        },
        None => DoctorCheck {
            name: format!("cli:{name}"),
            passed: false,
            advisory: true,
            detail: format!("optional CLI '{name}' not found in PATH (recommended)"),
        },
    }
}

fn check_private_dir(codex_home: &Path, subdir: &str) -> DoctorCheck {
    let dir = codex_home.join(subdir);
    if !dir.is_dir() {
        return DoctorCheck {
            name: format!("dir:{subdir}"),
            passed: false,
            advisory: false,
            detail: format!("missing directory: {}", dir.display()),
        };
    }

    #[cfg(unix)]
    {
        match fs::metadata(&dir) {
            Ok(meta) => {
                let mode = meta.permissions().mode() & 0o777;
                if (mode & 0o077) != 0 {
                    return DoctorCheck {
                        name: format!("dir:{subdir}"),
                        passed: false,
                        advisory: false,
                        detail: format!(
                            "{} has overly permissive mode {:03o} (expected 700)",
                            dir.display(),
                            mode
                        ),
                    };
                }
                DoctorCheck {
                    name: format!("dir:{subdir}"),
                    passed: true,
                    advisory: false,
                    detail: format!("{} (mode {:03o})", dir.display(), mode),
                }
            }
            Err(e) => DoctorCheck {
                name: format!("dir:{subdir}"),
                passed: false,
                advisory: false,
                detail: format!("failed to stat {}: {e}", dir.display()),
            },
        }
    }

    #[cfg(not(unix))]
    {
        DoctorCheck {
            name: format!("dir:{subdir}"),
            passed: true,
            advisory: false,
            detail: format!("{}", dir.display()),
        }
    }
}

pub fn cmd_doctor(codex_home: &Path, notify_test: bool, json: bool) -> i32 {
    let report = run_doctor(codex_home, notify_test);
    if json {
        match serde_json::to_string_pretty(&report) {
            Ok(out) => println!("{out}"),
            Err(e) => {
                eprintln!("codex-harness doctor: failed to serialize JSON: {e}");
                return 1;
            }
        }
    } else {
        for check in &report.checks {
            let badge = if check.passed {
                "OK"
            } else if check.advisory {
                "WARN"
            } else {
                "FAIL"
            };
            println!("[{badge}] {}: {}", check.name, check.detail);
        }
    }
    if report.ok {
        0
    } else {
        1
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    #[test]
    fn symlink_health_detects_broken_and_valid_symlinks() {
        let dir = TempDir::new().unwrap();
        let target = dir.path().join("target.toml");
        fs::write(&target, "ok = true\n").unwrap();

        #[cfg(unix)]
        {
            std::os::unix::fs::symlink(&target, dir.path().join("config.toml")).unwrap();
            let res_ok = check_symlink_health(dir.path());
            assert!(res_ok.passed, "expected ok, got {}", res_ok.detail);

            std::os::unix::fs::symlink(
                dir.path().join("nonexistent"),
                dir.path().join("hooks.json"),
            )
            .unwrap();
            let res_bad = check_symlink_health(dir.path());
            assert!(!res_bad.passed);
            assert!(res_bad.detail.contains("hooks.json"));
        }
    }

    #[test]
    fn private_dir_check_enforces_700_permissions() {
        let dir = TempDir::new().unwrap();
        let res_missing = check_private_dir(dir.path(), "state");
        assert!(!res_missing.passed);

        let state_dir = dir.path().join("state");
        fs::create_dir_all(&state_dir).unwrap();
        #[cfg(unix)]
        {
            fs::set_permissions(&state_dir, fs::Permissions::from_mode(0o755)).unwrap();
            let res_perm = check_private_dir(dir.path(), "state");
            assert!(!res_perm.passed);

            fs::set_permissions(&state_dir, fs::Permissions::from_mode(0o700)).unwrap();
            let res_ok = check_private_dir(dir.path(), "state");
            assert!(res_ok.passed, "expected ok, got {}", res_ok.detail);
        }
    }

    #[test]
    fn config_not_symlink_check_rejects_missing_and_symlink_and_accepts_regular_file() {
        let dir = TempDir::new().unwrap();
        let res_missing = check_config_not_symlink(dir.path());
        assert!(!res_missing.passed);

        #[cfg(unix)]
        {
            let target = dir.path().join("config.base.toml");
            fs::write(&target, "model = \"gpt-6.3-astra\"\n").unwrap();
            let cfg = dir.path().join("config.toml");
            std::os::unix::fs::symlink(&target, &cfg).unwrap();
            let res_sym = check_config_not_symlink(dir.path());
            assert!(!res_sym.passed);
            assert!(res_sym.detail.contains("symlink"));

            fs::remove_file(&cfg).unwrap();
            fs::write(&cfg, "model = \"gpt-6.3-astra\"\n").unwrap();
            let res_ok = check_config_not_symlink(dir.path());
            assert!(res_ok.passed, "expected ok, got {}", res_ok.detail);
        }
    }
}
