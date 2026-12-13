pub mod cli;
pub mod doctor;
pub mod hooks;
pub mod notify;
pub mod policy;
pub mod redact;
pub mod sync_config;
pub mod telemetry;
pub mod validate;
pub mod worktree;

use std::path::{Path, PathBuf};

/// Resolve CODEX_HOME in priority order: explicit CLI override -> $CODEX_HOME -> ~/.codex.
pub fn resolve_codex_home(override_dir: Option<&Path>) -> PathBuf {
    if let Some(p) = override_dir {
        return p.to_path_buf();
    }
    if let Ok(env_val) = std::env::var("CODEX_HOME") {
        let trimmed = env_val.trim();
        if !trimmed.is_empty() {
            return PathBuf::from(trimmed);
        }
    }
    dirs::home_dir()
        .unwrap_or_else(|| PathBuf::from("."))
        .join(".codex")
}
