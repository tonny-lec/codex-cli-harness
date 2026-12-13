use globset::Glob;
use regex::Regex;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct Policy {
    pub version: u32,
    pub stop_gate: StopGatePolicy,
    pub post_tool: PostToolPolicy,
    pub protected_paths: ProtectedPathsPolicy,
    pub git_guard: GitGuardPolicy,
    pub rule_beating: RuleBeatingPolicy,
    pub secrets: SecretsPolicy,
    #[serde(default)]
    pub followup_stance: FollowupStancePolicy,
    #[serde(default)]
    pub stop_guard: StopGuardPolicy,
}

fn default_true() -> bool {
    true
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct FollowupStancePolicy {
    #[serde(default = "default_true")]
    pub enabled: bool,
}

impl Default for FollowupStancePolicy {
    fn default() -> Self {
        Self { enabled: true }
    }
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct StopGuardPolicy {
    #[serde(default = "default_true")]
    pub enabled: bool,
    #[serde(default = "default_true")]
    pub check_suppressions: bool,
    #[serde(default = "default_true")]
    pub check_local_paths: bool,
    #[serde(default = "default_true")]
    pub check_nested_repo_pollution: bool,
}

impl Default for StopGuardPolicy {
    fn default() -> Self {
        Self {
            enabled: true,
            check_suppressions: true,
            check_local_paths: true,
            check_nested_repo_pollution: true,
        }
    }
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct StopGatePolicy {
    pub max_blocks_per_turn: u32,
    pub verify_timeout_secs: u64,
    pub require_git_dirty_to_verify: bool,
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct PostToolPolicy {
    pub timeout_ms: u64,
    pub run_targeted_formatter: bool,
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct ProtectedPathsPolicy {
    pub blocked_globs: Vec<String>,
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct GitGuardPolicy {
    pub protected_branches: Vec<String>,
    pub forbid_commit_on_protected_branch: bool,
    pub forbid_add_all: bool,
    pub forbid_no_verify: bool,
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct RuleBeatingPolicy {
    pub patterns: Vec<String>,
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq)]
pub struct SecretsPolicy {
    pub regexes: Vec<String>,
}

impl Policy {
    /// Load and validate `<codex_home>/harness-policy.toml`.
    pub fn load(codex_home: &Path) -> Result<Self, String> {
        let path = codex_home.join("harness-policy.toml");
        let content = fs::read_to_string(&path)
            .map_err(|e| format!("failed to read {}: {e}", path.display()))?;
        Self::parse_and_validate(&content, &path)
    }

    pub fn parse_and_validate(content: &str, source_path: &Path) -> Result<Self, String> {
        let policy: Policy = toml::from_str(content)
            .map_err(|e| format!("failed to parse {}: {e}", source_path.display()))?;
        policy.validate()?;
        Ok(policy)
    }

    pub fn validate(&self) -> Result<(), String> {
        if self.version != 1 {
            return Err(format!(
                "unsupported harness-policy.toml version {} (expected 1)",
                self.version
            ));
        }
        if self.stop_gate.max_blocks_per_turn == 0 {
            return Err("stop_gate.max_blocks_per_turn must be >= 1".to_string());
        }
        if self.stop_gate.verify_timeout_secs == 0 {
            return Err("stop_gate.verify_timeout_secs must be >= 1".to_string());
        }
        if self.post_tool.timeout_ms == 0 {
            return Err("post_tool.timeout_ms must be >= 1".to_string());
        }

        for raw_glob in &self.protected_paths.blocked_globs {
            let pat = raw_glob.strip_prefix('!').unwrap_or(raw_glob);
            if pat.trim().is_empty() {
                return Err(format!(
                    "empty glob pattern in protected_paths.blocked_globs: {raw_glob:?}"
                ));
            }
            Glob::new(pat).map_err(|e| {
                format!("invalid glob pattern in protected_paths.blocked_globs ({raw_glob:?}): {e}")
            })?;
        }

        for pat in &self.secrets.regexes {
            Regex::new(pat)
                .map_err(|e| format!("invalid regex in secrets.regexes ({pat:?}): {e}"))?;
        }

        Ok(())
    }

    /// Check whether a candidate file path matches `protected_paths.blocked_globs`,
    /// evaluating positive and `!`-negated rules in order (last match wins).
    pub fn is_path_protected(&self, candidate: &str) -> bool {
        self.protected_path_matcher()(candidate)
    }

    pub(crate) fn protected_path_matcher(&self) -> impl Fn(&str) -> bool {
        let patterns: Vec<_> = self
            .protected_paths
            .blocked_globs
            .iter()
            .filter_map(|raw| {
                let pattern = raw.strip_prefix('!').unwrap_or(raw);
                Glob::new(pattern)
                    .ok()
                    .map(|glob| (glob.compile_matcher(), !raw.starts_with('!')))
            })
            .collect();
        move |candidate| {
            let normalized = normalize_path_for_glob(candidate);
            !normalized.is_empty()
                && patterns
                    .iter()
                    .rev()
                    .find(|(pattern, _)| pattern.is_match(&normalized))
                    .is_some_and(|(_, blocked)| *blocked)
        }
    }
}

fn normalize_path_for_glob(candidate: &str) -> String {
    let mut s = candidate.trim().replace('\\', "/");
    while let Some(stripped) = s.strip_prefix("./") {
        s = stripped.to_string();
    }
    s
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    fn sample_policy_toml() -> &'static str {
        r##"
version = 1

[stop_gate]
max_blocks_per_turn = 3
verify_timeout_secs = 120
require_git_dirty_to_verify = true

[post_tool]
timeout_ms = 800
run_targeted_formatter = true

[protected_paths]
blocked_globs = [
  "**/.env",
  "**/.env.*",
  "!**/.env.example",
  "**/*.pem",
  "**/*.key",
  "**/*id_rsa*",
  "**/*id_ed25519*",
  "**/.aws/credentials",
  "**/.npmrc",
  "**/.pypirc",
]

[git_guard]
protected_branches = ["main", "master", "production"]
forbid_commit_on_protected_branch = true
forbid_add_all = true
forbid_no_verify = true

[rule_beating]
patterns = ["@ts-ignore", "eslint-disable", "#[allow(", "# noqa", "type: ignore"]

[secrets]
regexes = [
  "sk-[A-Za-z0-9]{20,}",
  "ghp_[A-Za-z0-9]{30,}",
  "AKIA[0-9A-Z]{16}",
  "-----BEGIN (RSA|EC|OPENSSH|PRIVATE) KEY-----",
]
"##
    }

    #[test]
    fn load_valid_policy_and_check_protected_paths() {
        let dir = TempDir::new().unwrap();
        fs::write(dir.path().join("harness-policy.toml"), sample_policy_toml()).unwrap();

        let policy = Policy::load(dir.path()).expect("policy should load");
        assert_eq!(policy.version, 1);
        assert_eq!(policy.stop_gate.max_blocks_per_turn, 3);
        assert!(policy.git_guard.forbid_no_verify);

        assert!(policy.is_path_protected(".env"));
        assert!(policy.is_path_protected("./.env"));
        assert!(policy.is_path_protected("apps/web/.env.local"));
        assert!(policy.is_path_protected("/Users/alice/repo/.env.production"));
        assert!(!policy.is_path_protected(".env.example"));
        assert!(!policy.is_path_protected("apps/web/.env.example"));
        assert!(policy.is_path_protected("/home/u/.ssh/id_ed25519"));
        assert!(policy.is_path_protected("certs/server.pem"));
        assert!(!policy.is_path_protected("src/main.rs"));
    }

    #[test]
    fn load_rejects_missing_or_corrupted_policy() {
        let dir = TempDir::new().unwrap();
        assert!(Policy::load(dir.path()).is_err());

        fs::write(dir.path().join("harness-policy.toml"), "not = [valid toml").unwrap();
        assert!(Policy::load(dir.path()).is_err());
    }

    #[test]
    fn load_rejects_invalid_version_regex_or_glob() {
        let bad_version = sample_policy_toml().replacen("version = 1", "version = 2", 1);
        assert!(Policy::parse_and_validate(&bad_version, Path::new("test.toml")).is_err());

        let bad_regex = sample_policy_toml().replacen("sk-[A-Za-z0-9]{20,}", "[unclosed(", 1);
        assert!(Policy::parse_and_validate(&bad_regex, Path::new("test.toml")).is_err());

        let bad_glob = sample_policy_toml().replacen("**/*.pem", "**/{unclosed", 1);
        assert!(Policy::parse_and_validate(&bad_glob, Path::new("test.toml")).is_err());
    }
}
