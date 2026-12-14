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

/// Only constrain existing permissions. Do not make a read-only directory writable.
pub(crate) fn runtime_dir(home: &Path, name: &str) -> Result<PathBuf, String> {
    let dir = home.join(name);
    let mut builder = std::fs::DirBuilder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder
        .recursive(true)
        .create(&dir)
        .map_err(|e| format!("cannot create {name}: {e}"))?;
    let meta = dir
        .symlink_metadata()
        .map_err(|e| format!("cannot inspect {name}: {e}"))?;
    if !meta.is_dir() {
        return Err(format!("expected a private {name} directory"));
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let mode = meta.permissions().mode();
        if mode & 0o700 != 0o700 {
            return Err(format!("private {name} directory is not writable"));
        }
        if mode & 0o077 != 0 {
            std::fs::set_permissions(&dir, std::fs::Permissions::from_mode(0o700))
                .map_err(|e| format!("cannot restrict {name}: {e}"))?;
        }
    }
    Ok(dir)
}

pub(crate) fn regular_or_absent(path: &Path) -> bool {
    match path.symlink_metadata() {
        Ok(info) => {
            #[cfg(unix)]
            {
                use std::os::unix::fs::MetadataExt;
                if info.nlink() != 1 {
                    return false;
                }
            }
            info.is_file()
        }
        Err(e) => e.kind() == std::io::ErrorKind::NotFound,
    }
}

/// Resolve CODEX_HOME in priority order: explicit CLI override -> $CODEX_HOME -> ~/.codex.
pub fn resolve_codex_home(override_dir: Option<&Path>) -> PathBuf {
    if let Some(p) = override_dir {
        // An explicit relative CLI argument is anchored once, before any child changes cwd.
        return std::path::absolute(p).unwrap_or_default();
    }
    if let Ok(env_val) = std::env::var("CODEX_HOME") {
        if !env_val.is_empty() {
            return PathBuf::from(env_val);
        }
    }
    dirs::home_dir()
        .map(|home| home.join(".codex"))
        .unwrap_or_default()
}
