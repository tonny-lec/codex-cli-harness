use crate::policy::Policy;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

#[cfg(unix)]
use std::os::unix::fs::PermissionsExt;

pub const AGENTS_MD_MAX_BYTES: usize = 4096;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct ValidationCheck {
    pub name: String,
    pub passed: bool,
    pub advisory: bool,
    pub detail: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct ValidationReport {
    pub ok: bool,
    pub checks: Vec<ValidationCheck>,
}

/// Validate `<codex_home>` static configuration, budgets, skills, agents, policy, and hooks.
pub fn validate_codex_home(codex_home: &Path, strict: bool) -> ValidationReport {
    let mut checks = Vec::new();

    // 1. config.toml (fallback to config.base.toml) (+ optional *.config.toml profile configs)
    checks.push(check_config_toml(codex_home));
    if codex_home.join("config.toml").is_file() && codex_home.join("config.base.toml").is_file() {
        checks.push(check_named_config_toml(codex_home, "config.base.toml"));
    }
    checks.extend(check_profile_configs(codex_home));

    // 2. AGENTS.md byte budget (<= 4096 bytes)
    checks.push(check_agents_md(codex_home));

    // 3. harness-policy.toml
    checks.push(check_policy(codex_home));

    // 4. hooks.json syntax & referenced command executables
    checks.extend(check_hooks_json(codex_home, false));

    // 5. agents/*.toml
    checks.extend(check_agents_dir(codex_home));

    // 6. skills/*/SKILL.md YAML frontmatter (name, description)
    checks.extend(check_skills_dir(codex_home));

    // 7. Optional Codex CLI schema verification
    if let Some(check) = check_codex_cli_schema(codex_home, strict) {
        checks.push(check);
    }

    let ok = checks.iter().all(|c| c.passed || c.advisory);
    ValidationReport { ok, checks }
}

fn check_config_toml(codex_home: &Path) -> ValidationCheck {
    let primary = codex_home.join("config.toml");
    let file_name = if primary.exists() || !codex_home.join("config.base.toml").exists() {
        "config.toml"
    } else {
        "config.base.toml"
    };
    check_named_config_toml(codex_home, file_name)
}

fn check_named_config_toml(codex_home: &Path, file_name: &str) -> ValidationCheck {
    let path = codex_home.join(file_name);
    match fs::read_to_string(&path) {
        Ok(content) => match toml::from_str::<toml::Value>(&content) {
            Ok(val) => {
                if val.get("profiles").is_some() || val.get("profile").is_some() {
                    return ValidationCheck {
                        name: file_name.to_string(),
                        passed: false,
                        advisory: false,
                        detail: format!(
                            "legacy `profile` / `[profiles.*]` found in {file_name}; Codex 0.172+ requires `<name>.config.toml` files"
                        ),
                    };
                }
                if let Some(agents_tbl) = val.get("agents").and_then(|v| v.as_table()) {
                    for (role, entry) in agents_tbl {
                        if let Some(cfg_file) = entry.get("config_file").and_then(|v| v.as_str()) {
                            let resolved = if cfg_file.starts_with("~/")
                                || cfg_file.starts_with("$HOME")
                                || cfg_file.starts_with("${HOME}")
                            {
                                PathBuf::from(expand_home_vars(cfg_file))
                            } else {
                                let p = PathBuf::from(cfg_file);
                                if p.is_absolute() {
                                    p
                                } else {
                                    codex_home.join(p)
                                }
                            };
                            if !resolved.is_file() {
                                return ValidationCheck {
                                    name: file_name.to_string(),
                                    passed: false,
                                    advisory: false,
                                    detail: format!(
                                        "[agents.{role}].config_file missing: {}",
                                        resolved.display()
                                    ),
                                };
                            }
                        }
                    }
                }
                ValidationCheck {
                    name: file_name.to_string(),
                    passed: true,
                    advisory: false,
                    detail: format!("valid TOML ({})", path.display()),
                }
            }
            Err(e) => ValidationCheck {
                name: file_name.to_string(),
                passed: false,
                advisory: false,
                detail: format!("invalid TOML in {}: {e}", path.display()),
            },
        },
        Err(e) => ValidationCheck {
            name: file_name.to_string(),
            passed: false,
            advisory: false,
            detail: format!("failed to read {}: {e}", path.display()),
        },
    }
}

fn check_profile_configs(codex_home: &Path) -> Vec<ValidationCheck> {
    let mut out = Vec::new();
    let Ok(entries) = fs::read_dir(codex_home) else {
        return out;
    };
    let mut paths: Vec<PathBuf> = entries
        .flatten()
        .map(|e| e.path())
        .filter(|p| {
            p.file_name()
                .and_then(|n| n.to_str())
                .map(|n| n.ends_with(".config.toml") && n != "config.toml")
                .unwrap_or(false)
        })
        .collect();
    paths.sort();

    for path in paths {
        let name = path
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("profile.config.toml")
            .to_string();
        match fs::read_to_string(&path) {
            Ok(content) => match toml::from_str::<toml::Value>(&content) {
                Ok(_) => out.push(ValidationCheck {
                    name,
                    passed: true,
                    advisory: false,
                    detail: format!("valid profile TOML ({})", path.display()),
                }),
                Err(e) => out.push(ValidationCheck {
                    name,
                    passed: false,
                    advisory: false,
                    detail: format!("invalid profile TOML in {}: {e}", path.display()),
                }),
            },
            Err(e) => out.push(ValidationCheck {
                name,
                passed: false,
                advisory: false,
                detail: format!("failed to read {}: {e}", path.display()),
            }),
        }
    }
    out
}

fn check_agents_md(codex_home: &Path) -> ValidationCheck {
    let path = codex_home.join("AGENTS.md");
    match fs::read(&path) {
        Ok(bytes) => {
            let len = bytes.len();
            if len <= AGENTS_MD_MAX_BYTES {
                ValidationCheck {
                    name: "AGENTS.md".to_string(),
                    passed: true,
                    advisory: false,
                    detail: format!("{len} / {AGENTS_MD_MAX_BYTES} bytes"),
                }
            } else {
                ValidationCheck {
                    name: "AGENTS.md".to_string(),
                    passed: false,
                    advisory: false,
                    detail: format!(
                        "{len} bytes exceeds strict budget of {AGENTS_MD_MAX_BYTES} bytes"
                    ),
                }
            }
        }
        Err(e) => ValidationCheck {
            name: "AGENTS.md".to_string(),
            passed: false,
            advisory: false,
            detail: format!("failed to read {}: {e}", path.display()),
        },
    }
}

fn check_policy(codex_home: &Path) -> ValidationCheck {
    match Policy::load(codex_home) {
        Ok(_) => ValidationCheck {
            name: "harness-policy.toml".to_string(),
            passed: true,
            advisory: false,
            detail: "valid policy, globs, and regexes".to_string(),
        },
        Err(e) => ValidationCheck {
            name: "harness-policy.toml".to_string(),
            passed: false,
            advisory: false,
            detail: e,
        },
    }
}

pub(crate) fn check_hooks_json(codex_home: &Path, require_harness: bool) -> Vec<ValidationCheck> {
    let path = codex_home.join("hooks.json");
    let raw = match fs::read_to_string(&path) {
        Ok(s) => s,
        Err(e) => {
            return vec![ValidationCheck {
                name: "hooks.json".to_string(),
                passed: false,
                advisory: false,
                detail: format!("failed to read {}: {e}", path.display()),
            }];
        }
    };

    let parsed: Value = match serde_json::from_str(&raw) {
        Ok(v) => v,
        Err(e) => {
            return vec![ValidationCheck {
                name: "hooks.json".to_string(),
                passed: false,
                advisory: false,
                detail: format!("invalid JSON in {}: {e}", path.display()),
            }];
        }
    };

    let events_obj = match parsed.get("hooks").and_then(|v| v.as_object()) {
        Some(obj) => obj,
        None => match parsed.as_object() {
            Some(obj) => obj,
            None => {
                return vec![ValidationCheck {
                    name: "hooks.json".to_string(),
                    passed: false,
                    advisory: false,
                    detail: "hooks.json root must be a JSON object".to_string(),
                }];
            }
        },
    };

    let mut commands = Vec::new();
    collect_hook_commands(events_obj, &mut commands);
    if commands.is_empty() {
        return vec![ValidationCheck {
            name: "hooks.json".to_string(),
            passed: false,
            advisory: false,
            detail: "no hook command entries found in hooks.json".to_string(),
        }];
    }

    let mut checks = vec![ValidationCheck {
        name: "hooks.json".to_string(),
        passed: true,
        advisory: false,
        detail: format!("valid JSON ({} command hook(s))", commands.len()),
    }];

    if require_harness {
        for (event, argument) in [
            ("SessionStart", "session-start"),
            ("SessionEnd", "session-end"),
            ("PreToolUse", "pre-tool-use"),
            ("PostToolUse", "post-tool-use"),
            ("Stop", "stop"),
            ("PermissionRequest", "permission-request"),
            ("UserPromptSubmit", "user-prompt-submit"),
        ] {
            if !commands
                .iter()
                .any(|(key, command)| key == event && is_harness_command(command, argument))
            {
                checks.push(ValidationCheck {
                    name: format!("hooks.json:{event}"),
                    passed: false,
                    advisory: false,
                    detail: format!("missing codex-harness hook {argument}"),
                });
            }
        }
    }

    for (event_name, cmd_str) in commands {
        let check_name = format!("hooks.json:{event_name}");
        match verify_command_executable(&cmd_str) {
            Ok(resolved) => checks.push(ValidationCheck {
                name: check_name,
                passed: true,
                advisory: false,
                detail: format!("executable found: {}", resolved.display()),
            }),
            Err(reason) => checks.push(ValidationCheck {
                name: check_name,
                passed: false,
                advisory: false,
                detail: reason,
            }),
        }
    }

    checks
}

fn collect_hook_commands(
    events_obj: &serde_json::Map<String, Value>,
    out: &mut Vec<(String, String)>,
) {
    for (event_name, val) in events_obj {
        let Some(entries) = val.as_array() else {
            continue;
        };
        for entry in entries {
            if let Some(cmd) = entry.get("command").and_then(|c| c.as_str()) {
                out.push((event_name.clone(), cmd.to_string()));
            }
            if let Some(nested) = entry.get("hooks").and_then(|h| h.as_array()) {
                for hook in nested {
                    if let Some(cmd) = hook.get("command").and_then(|c| c.as_str()) {
                        out.push((event_name.clone(), cmd.to_string()));
                    }
                }
            }
        }
    }
}

fn is_harness_command(command: &str, argument: &str) -> bool {
    let Some(program) = command.trim().strip_suffix(&format!(" hook {argument}")) else {
        return false;
    };
    let quoted = program.strip_prefix('"').and_then(|s| s.strip_suffix('"'));
    let expanded = expand_home_vars(quoted.unwrap_or(program));
    let path = Path::new(&expanded);
    path.is_absolute()
        && path.file_name().is_some_and(|name| name == "codex-harness")
        && (quoted.is_some() || !expanded.contains(char::is_whitespace))
}

fn verify_command_executable(command_str: &str) -> Result<PathBuf, String> {
    let token = extract_first_token(command_str)
        .ok_or_else(|| format!("empty hook command: {command_str:?}"))?;
    let expanded = expand_home_vars(&token);

    if expanded.contains('/') {
        let path = PathBuf::from(&expanded);
        if !path.is_file() {
            return Err(format!("hook binary does not exist: {}", path.display()));
        }
        if !is_executable(&path) {
            return Err(format!("hook binary is not executable: {}", path.display()));
        }
        Ok(path)
    } else {
        find_executable_in_path(&expanded)
            .ok_or_else(|| format!("hook command '{expanded}' not found or not executable in PATH"))
    }
}

fn extract_first_token(input: &str) -> Option<String> {
    let trimmed = input.trim();
    if trimmed.is_empty() {
        return None;
    }
    if let Some(rest) = trimmed.strip_prefix('"') {
        return rest.split('"').next().map(|s| s.to_string());
    }
    if let Some(rest) = trimmed.strip_prefix('\'') {
        return rest.split('\'').next().map(|s| s.to_string());
    }
    trimmed.split_whitespace().next().map(|s| s.to_string())
}

fn expand_home_vars(token: &str) -> String {
    let home = env::var("HOME")
        .ok()
        .filter(|s| !s.is_empty())
        .or_else(|| dirs::home_dir().map(|p| p.to_string_lossy().into_owned()))
        .unwrap_or_default();
    if home.is_empty() {
        return token.to_string();
    }
    if let Some(rest) = token.strip_prefix("$HOME") {
        if rest.is_empty() || rest.starts_with('/') {
            return format!("{home}{rest}");
        }
    }
    if let Some(rest) = token.strip_prefix("${HOME}") {
        return format!("{home}{rest}");
    }
    if let Some(rest) = token.strip_prefix("~/") {
        return format!("{home}/{rest}");
    }
    token.to_string()
}

pub(crate) fn is_executable(path: &Path) -> bool {
    let Ok(meta) = fs::metadata(path) else {
        return false;
    };
    if !meta.is_file() {
        return false;
    }
    #[cfg(unix)]
    {
        (meta.permissions().mode() & 0o111) != 0
    }
    #[cfg(not(unix))]
    {
        true
    }
}

pub(crate) fn find_executable_in_path(name: &str) -> Option<PathBuf> {
    let path_var = env::var_os("PATH")?;
    for dir in env::split_paths(&path_var) {
        if !dir.is_absolute() {
            continue;
        }
        let candidate = dir.join(name);
        if is_executable(&candidate) {
            return Some(candidate);
        }
    }
    None
}

/// Never run a PATH program supplied by the checkout while inspecting that checkout.
pub(crate) fn external_executable(name: &str, cwd: &Path) -> Option<PathBuf> {
    let cwd = cwd.canonicalize().ok()?;
    let root = cwd
        .ancestors()
        .find(|dir| dir.join(".git").symlink_metadata().is_ok())
        .unwrap_or(&cwd);
    let program = find_executable_in_path(name)?;
    let actual = program.canonicalize().ok()?;
    (!actual.starts_with(root) && !program.starts_with(root)).then_some(program)
}

fn check_agents_dir(codex_home: &Path) -> Vec<ValidationCheck> {
    let agents_dir = codex_home.join("agents");
    if !agents_dir.exists() {
        return vec![ValidationCheck {
            name: "agents/".to_string(),
            passed: false,
            advisory: false,
            detail: format!("agents directory missing: {}", agents_dir.display()),
        }];
    }

    let entries = match fs::read_dir(&agents_dir) {
        Ok(e) => e,
        Err(e) => {
            return vec![ValidationCheck {
                name: "agents/".to_string(),
                passed: false,
                advisory: false,
                detail: format!("failed to read {}: {e}", agents_dir.display()),
            }];
        }
    };

    let mut files: Vec<PathBuf> = entries
        .flatten()
        .map(|e| e.path())
        .filter(|p| p.extension().and_then(|s| s.to_str()) == Some("toml"))
        .collect();
    files.sort();

    if files.is_empty() {
        return vec![ValidationCheck {
            name: "agents/".to_string(),
            passed: false,
            advisory: false,
            detail: format!(
                "no *.toml agent definitions found in {}",
                agents_dir.display()
            ),
        }];
    }

    let mut checks = Vec::new();
    for file in files {
        let label = format!(
            "agents/{}",
            file.file_name()
                .and_then(|n| n.to_str())
                .unwrap_or("agent.toml")
        );
        match fs::read_to_string(&file) {
            Ok(content) => match toml::from_str::<toml::Value>(&content) {
                Ok(val) => {
                    let has_desc = val
                        .get("description")
                        .and_then(|v| v.as_str())
                        .map(|s| !s.trim().is_empty())
                        .unwrap_or(false);
                    let has_instr = val
                        .get("developer_instructions")
                        .and_then(|v| v.as_str())
                        .map(|s| !s.trim().is_empty())
                        .unwrap_or(false);
                    if has_desc && has_instr {
                        checks.push(ValidationCheck {
                            name: label,
                            passed: true,
                            advisory: false,
                            detail: "valid agent TOML".to_string(),
                        });
                    } else {
                        checks.push(ValidationCheck {
                            name: label,
                            passed: false,
                            advisory: false,
                            detail: "agent TOML must define non-empty `description` and `developer_instructions`"
                                .to_string(),
                        });
                    }
                }
                Err(e) => checks.push(ValidationCheck {
                    name: label,
                    passed: false,
                    advisory: false,
                    detail: format!("invalid TOML: {e}"),
                }),
            },
            Err(e) => checks.push(ValidationCheck {
                name: label,
                passed: false,
                advisory: false,
                detail: format!("failed to read: {e}"),
            }),
        }
    }
    checks
}

fn check_skills_dir(codex_home: &Path) -> Vec<ValidationCheck> {
    let skills_dir = codex_home.join("skills");
    if !skills_dir.exists() {
        return vec![ValidationCheck {
            name: "skills/".to_string(),
            passed: false,
            advisory: false,
            detail: format!("skills directory missing: {}", skills_dir.display()),
        }];
    }

    let entries = match fs::read_dir(&skills_dir) {
        Ok(e) => e,
        Err(e) => {
            return vec![ValidationCheck {
                name: "skills/".to_string(),
                passed: false,
                advisory: false,
                detail: format!("failed to read {}: {e}", skills_dir.display()),
            }];
        }
    };

    let mut skill_dirs: Vec<PathBuf> = entries
        .flatten()
        .map(|e| e.path())
        .filter(|p| {
            let name = p.file_name().and_then(|n| n.to_str()).unwrap_or("");
            !name.starts_with('.') && p.is_dir()
        })
        .collect();
    skill_dirs.sort();

    if skill_dirs.is_empty() {
        return vec![ValidationCheck {
            name: "skills/".to_string(),
            passed: false,
            advisory: false,
            detail: format!("no skill directories found in {}", skills_dir.display()),
        }];
    }

    let mut checks = Vec::new();
    for dir in skill_dirs {
        let skill_name = dir
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("skill")
            .to_string();
        let skill_md = dir.join("SKILL.md");
        let label = format!("skills/{skill_name}/SKILL.md");

        match fs::read_to_string(&skill_md) {
            Ok(content) => match parse_skill_frontmatter(&content) {
                Ok((name, desc)) => checks.push(ValidationCheck {
                    name: label,
                    passed: true,
                    advisory: false,
                    detail: format!("name={name:?}, description_len={}", desc.len()),
                }),
                Err(reason) => checks.push(ValidationCheck {
                    name: label,
                    passed: false,
                    advisory: false,
                    detail: reason,
                }),
            },
            Err(e) => checks.push(ValidationCheck {
                name: label,
                passed: false,
                advisory: false,
                detail: format!("failed to read {}: {e}", skill_md.display()),
            }),
        }
    }
    checks
}

/// Parse YAML frontmatter from SKILL.md and require non-empty `name` and `description`.
pub fn parse_skill_frontmatter(content: &str) -> Result<(String, String), String> {
    let normalized = content.replace("\r\n", "\n");
    let mut lines = normalized.lines();
    let Some(first) = lines.next() else {
        return Err("empty SKILL.md".to_string());
    };
    if first.trim() != "---" {
        return Err("SKILL.md must start with YAML frontmatter `---`".to_string());
    }

    let mut fm_lines = Vec::new();
    let mut found_end = false;
    for line in lines {
        if line.trim() == "---" {
            found_end = true;
            break;
        }
        fm_lines.push(line);
    }
    if !found_end {
        return Err("unterminated YAML frontmatter (missing closing `---`)".to_string());
    }

    let mut name: Option<String> = None;
    let mut description: Option<String> = None;
    let mut idx = 0;

    while idx < fm_lines.len() {
        let line = fm_lines[idx];
        let trimmed = line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') {
            idx += 1;
            continue;
        }

        if let Some((raw_key, raw_val)) = line.split_once(':') {
            let key = raw_key.trim();
            let val_trimmed = raw_val.trim();

            let parsed_val = if val_trimmed == "|"
                || val_trimmed == ">"
                || val_trimmed == "|-"
                || val_trimmed == ">-"
            {
                idx += 1;
                let mut block = Vec::new();
                while idx < fm_lines.len() {
                    let next_line = fm_lines[idx];
                    if next_line.starts_with(' ')
                        || next_line.starts_with('\t')
                        || next_line.trim().is_empty()
                    {
                        block.push(next_line.trim());
                        idx += 1;
                    } else {
                        break;
                    }
                }
                block.join(" ").trim().to_string()
            } else {
                idx += 1;
                unquote_yaml_scalar(val_trimmed)
            };

            match key {
                "name" => name = Some(parsed_val),
                "description" => description = Some(parsed_val),
                _ => {}
            }
        } else {
            idx += 1;
        }
    }

    let name = name
        .filter(|s| !s.trim().is_empty())
        .ok_or_else(|| "SKILL.md frontmatter missing non-empty `name`".to_string())?;
    let description = description
        .filter(|s| !s.trim().is_empty())
        .ok_or_else(|| "SKILL.md frontmatter missing non-empty `description`".to_string())?;

    Ok((name, description))
}

fn unquote_yaml_scalar(s: &str) -> String {
    if (s.starts_with('"') && s.ends_with('"') && s.len() >= 2)
        || (s.starts_with('\'') && s.ends_with('\'') && s.len() >= 2)
    {
        s[1..s.len() - 1].to_string()
    } else {
        s.to_string()
    }
}

fn check_codex_cli_schema(codex_home: &Path, strict: bool) -> Option<ValidationCheck> {
    let Some(codex_bin) = env::current_dir()
        .ok()
        .and_then(|cwd| external_executable("codex", &cwd))
    else {
        return strict.then(|| ValidationCheck {
            name: "codex-cli-schema".to_string(),
            passed: false,
            advisory: false,
            detail: "codex binary not found in PATH for --strict schema check".to_string(),
        });
    };

    if !strict {
        return Some(ValidationCheck {
            name: "codex-cli-schema".to_string(),
            passed: true,
            advisory: true,
            detail: format!(
                "codex CLI available at {} (pass --strict to run live schema check)",
                codex_bin.display()
            ),
        });
    }

    // The CLI can report an unrelated failure, for example a logged-out test home.
    // Only accept a complete, explicit config.load verdict. Never echo its diagnostics.
    let report = crate::hooks::verify::capture_output(
        Command::new(&codex_bin)
            .envs([("CODEX_HOME", codex_home)])
            .args(["--strict-config", "doctor", "--json"]),
        std::time::Duration::from_secs(20),
        2 * 1024 * 1024,
    );
    let passed = report.is_some_and(|(status, bytes)| {
        let Ok(json) = serde_json::from_slice::<Value>(&bytes) else {
            return false;
        };
        let Some(cfg) = json.pointer("/checks/config.load") else {
            return false;
        };
        (status.success() || (status.code() == Some(1) && json["overallStatus"] == "fail"))
            && cfg["status"] == "ok"
            && cfg["details"]["config.toml parse"] == "ok"
            && cfg["details"].get("startup warning").is_none()
            && ["startup warning hooks", "startup warning skills"]
                .iter()
                .all(|key| {
                    cfg["details"]
                        .get(key)
                        .is_none_or(|value| value == "0" || value == 0)
                })
    });
    Some(ValidationCheck {
        name: "codex-cli-schema".to_string(),
        passed,
        advisory: false,
        detail: if passed {
            "codex --strict-config doctor confirmed config.load with 0 startup warnings"
        } else {
            "cannot confirm config.load from codex --strict-config doctor (20s limit)"
        }
        .to_string(),
    })
}

pub fn cmd_validate(codex_home: &Path, strict: bool) -> i32 {
    let report = validate_codex_home(codex_home, strict);
    for check in &report.checks {
        let badge = if check.passed {
            "PASS"
        } else if check.advisory {
            "WARN"
        } else {
            "FAIL"
        };
        println!("[{badge}] {}: {}", check.name, check.detail);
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

    fn write_valid_fixture(dir: &Path, hook_bin: &Path) {
        fs::write(dir.join("config.toml"), "model = \"gpt-5.3-codex\"\n").unwrap();
        fs::write(
            dir.join("AGENTS.md"),
            "# Global Constitution\nKeep it concise.\n",
        )
        .unwrap();
        fs::write(
            dir.join("harness-policy.toml"),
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
blocked_globs = ["**/.env", "!**/.env.example"]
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
        )
        .unwrap();

        let hooks_json = serde_json::json!({
            "hooks": {
                "PreToolUse": [{
                    "matcher": ".*",
                    "hooks": [{
                        "type": "command",
                        "command": format!("{} hook pre-tool-use", hook_bin.display()),
                        "timeout": 5
                    }]
                }]
            }
        });
        fs::write(
            dir.join("hooks.json"),
            serde_json::to_string_pretty(&hooks_json).unwrap(),
        )
        .unwrap();

        fs::create_dir_all(dir.join("agents")).unwrap();
        fs::write(
            dir.join("agents/explorer.toml"),
            "name = \"explorer\"\ndescription = \"Read-only explorer\"\ndeveloper_instructions = \"Inspect safely.\"\n",
        )
        .unwrap();

        fs::create_dir_all(dir.join("skills/grill-spec")).unwrap();
        fs::write(
            dir.join("skills/grill-spec/SKILL.md"),
            "---\nname: grill-spec\ndescription: >\n  Interview requirements.\n---\n# Body\n",
        )
        .unwrap();
        // .system dot-dir should be ignored by skill validation
        fs::create_dir_all(dir.join("skills/.system/helper")).unwrap();
    }

    fn make_executable_stub(dir: &Path) -> PathBuf {
        let bin = dir.join("codex-harness-stub");
        fs::write(&bin, "#!/bin/sh\nexit 0\n").unwrap();
        #[cfg(unix)]
        fs::set_permissions(&bin, fs::Permissions::from_mode(0o755)).unwrap();
        bin
    }

    #[test]
    fn valid_codex_home_passes_all_checks() {
        let dir = TempDir::new().unwrap();
        let bin = make_executable_stub(dir.path());
        write_valid_fixture(dir.path(), &bin);

        let report = validate_codex_home(dir.path(), false);
        assert!(report.ok, "expected ok, got {:?}", report.checks);
    }

    #[test]
    fn fails_when_agents_md_exceeds_4096_bytes() {
        let dir = TempDir::new().unwrap();
        let bin = make_executable_stub(dir.path());
        write_valid_fixture(dir.path(), &bin);
        fs::write(dir.path().join("AGENTS.md"), "a".repeat(4097)).unwrap();

        let report = validate_codex_home(dir.path(), false);
        assert!(!report.ok);
        let agents_check = report
            .checks
            .iter()
            .find(|c| c.name == "AGENTS.md")
            .unwrap();
        assert!(!agents_check.passed);
    }

    #[test]
    fn fails_when_skill_frontmatter_missing_description() {
        let dir = TempDir::new().unwrap();
        let bin = make_executable_stub(dir.path());
        write_valid_fixture(dir.path(), &bin);
        fs::write(
            dir.path().join("skills/grill-spec/SKILL.md"),
            "---\nname: grill-spec\n---\n# Missing description\n",
        )
        .unwrap();

        let report = validate_codex_home(dir.path(), false);
        assert!(!report.ok);
    }

    #[test]
    fn fails_when_hook_binary_missing_or_not_executable() {
        let dir = TempDir::new().unwrap();
        let missing_bin = dir.path().join("does-not-exist");
        write_valid_fixture(dir.path(), &missing_bin);

        let report = validate_codex_home(dir.path(), false);
        assert!(!report.ok);

        // Create file without +x
        fs::write(&missing_bin, "#!/bin/sh\n").unwrap();
        #[cfg(unix)]
        {
            fs::set_permissions(&missing_bin, fs::Permissions::from_mode(0o644)).unwrap();
            let report2 = validate_codex_home(dir.path(), false);
            assert!(!report2.ok);
        }
    }
}
