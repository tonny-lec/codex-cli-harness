use super::{run_git, GitContext};
use crate::telemetry::Verification;
use std::fs;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::io::{self, Read};
use std::path::{Component, Path, PathBuf};

const MARKER: &str = ".codex-harness-profile";

pub(super) struct Target {
    pub root: PathBuf,
    pub repos: Vec<PathBuf>,
    pub legacy: bool,
    project_rel: Option<PathBuf>,
}

/// Suggestions and Sol must select a checkout only from an explicit local profile.
/// Stop's fallback scan of unmarked directories is not a project selection.
pub fn project_layout(cwd: &Path) -> Result<(PathBuf, &'static str), &'static str> {
    match cwd.join(MARKER).symlink_metadata() {
        Err(e) if e.kind() == io::ErrorKind::NotFound => {
            return Ok((PathBuf::from("."), ".codex/verify.sh"));
        }
        Err(_) => return Err("INVALID_VERIFY_TARGET"),
        Ok(_) => (),
    }
    let target =
        Target::resolve(cwd, &GitContext::for_tool(cwd))?.ok_or("INVALID_VERIFY_TARGET")?;
    let script = target.script_rel();
    Ok((target.project_rel.ok_or("INVALID_VERIFY_TARGET")?, script))
}

impl Target {
    // Explicit markers describe the checkout to inspect, independently of the
    // harness root that owns the script. Never substitute another repository.
    pub fn resolve(cwd: &Path, git: &GitContext) -> Result<Option<Self>, &'static str> {
        let target = Self::discover(cwd, git)?;
        if let Some(t) = &target {
            let script = t.script();
            if script.is_symlink() || (!t.legacy && t.root.join(".codex").is_symlink()) {
                return Err("INVALID_VERIFY_TARGET");
            }
        }
        Ok(target)
    }

    fn discover(cwd: &Path, git: &GitContext) -> Result<Option<Self>, &'static str> {
        let cwd = cwd.canonicalize().map_err(|_| "INVALID_VERIFY_TARGET")?;
        let root = git.repo_root.as_ref().unwrap_or(&cwd);
        if cwd != *root && cwd.join(MARKER).symlink_metadata().is_ok() {
            return Err("INVALID_VERIFY_TARGET");
        }
        let marker = root.join(MARKER);
        match marker.symlink_metadata() {
            Ok(m) if m.is_file() && m.len() <= 4096 => {
                return Self::from_marker(root, &marker)
                    .map(Some)
                    .ok_or("INVALID_VERIFY_TARGET")
            }
            Err(e) if e.kind() == io::ErrorKind::NotFound => (),
            _ => return Err("INVALID_VERIFY_TARGET"),
        }
        if let Some(repo) = &git.repo_root {
            return Ok(Some(Self {
                root: repo.clone(),
                repos: vec![repo.clone()],
                legacy: false,
                project_rel: None,
            }));
        }
        if cwd
            .ancestors()
            .any(|dir| dir.join(".git").symlink_metadata().is_ok())
        {
            return Err("GIT_STATUS_FAILED");
        }
        let mut repos = Vec::new();
        for entry in fs::read_dir(&cwd).map_err(|_| "INVALID_VERIFY_TARGET")? {
            let entry = entry.map_err(|_| "INVALID_VERIFY_TARGET")?;
            if entry.file_type().is_ok_and(|t| t.is_dir()) && entry.path().join(".git").exists() {
                repos.push(entry.path());
            }
        }
        repos.sort();
        Ok((!repos.is_empty()).then_some(Self {
            root: cwd,
            repos,
            legacy: false,
            project_rel: None,
        }))
    }

    fn from_marker(root: &Path, marker: &Path) -> Option<Self> {
        let text = fs::read_to_string(marker).ok()?;
        let (mut profile, mut relative) = (None, None);
        for line in text
            .lines()
            .map(str::trim)
            .filter(|s| !s.is_empty() && !s.starts_with('#'))
        {
            let (key, value) = line.split_once('=')?;
            match key.trim() {
                "profile" if profile.is_none() => profile = Some(value.trim()),
                "project_rel" if relative.is_none() => relative = Some(value.trim()),
                _ => return None,
            }
        }
        let legacy = match profile.unwrap_or("standard") {
            "standard" => false,
            "legacy" => true,
            _ => return None,
        };
        let rel = Path::new(relative?);
        if rel.as_os_str().is_empty() || rel.is_absolute() {
            return None;
        }
        // Scaffold also supports sibling checkouts such as ../dev.
        let mut repo = root.to_path_buf();
        for component in rel.components() {
            match component {
                Component::Normal(name) => repo.push(name),
                Component::ParentDir if root.starts_with(&repo) && repo.pop() => (),
                Component::CurDir => (),
                _ => return None,
            }
        }
        if (repo == root && rel != Path::new("."))
            || repo.canonicalize().ok()? != repo
            || (repo != root && root.starts_with(&repo))
            || !repo.join(".git").exists()
            || Path::new(&run_git(&repo, &["rev-parse", "--show-toplevel"])?) != repo
        {
            return None;
        }
        Some(Self {
            root: root.to_path_buf(),
            repos: vec![repo],
            legacy,
            project_rel: Some(rel.to_path_buf()),
        })
    }

    pub fn nested(&self) -> bool {
        self.repos[0] != self.root
    }

    pub fn script_rel(&self) -> &'static str {
        if self.legacy {
            "verify.sh"
        } else {
            ".codex/verify.sh"
        }
    }

    pub fn script(&self) -> PathBuf {
        self.root.join(self.script_rel())
    }

    pub fn status(&self) -> Result<Vec<RepoStatus>, &'static str> {
        self.repos
            .iter()
            .map(|repo| RepoStatus::read(repo).ok_or("GIT_STATUS_FAILED"))
            .collect()
    }

    pub fn evidence(
        &self,
        status: &[RepoStatus],
        protected: &impl Fn(&str) -> bool,
    ) -> io::Result<Verification> {
        let mut state = DefaultHasher::new();
        self.root.hash(&mut state);
        let mut revisions = Vec::new();
        for s in status {
            revisions.push(&s.head);
            s.raw.hash(&mut state);
            for (_, rel) in &s.entries {
                if protected(rel) {
                    return Err(io::ErrorKind::PermissionDenied.into());
                }
                hash_path(&s.repo.join(rel), &mut state)?;
            }
        }
        let script = self.script();
        let mut check = DefaultHasher::new();
        self.script_rel().hash(&mut check);
        if !script.is_file() || script.is_symlink() {
            return Err(io::ErrorKind::InvalidData.into());
        }
        hash_path(&script, &mut check)?;
        Ok(Verification {
            target_id: Some(id(&self.repos)),
            revision: Some(id(&revisions)),
            snapshot: Some(format!("{:016x}", state.finish())),
            script_id: Some(format!("{:016x}", check.finish())),
            ..Verification::default()
        })
    }
}

pub(super) struct RepoStatus {
    pub repo: PathBuf,
    pub entries: Vec<(String, String)>,
    pub head: String,
    raw: Vec<u8>,
}

impl RepoStatus {
    pub(super) fn read(repo: &Path) -> Option<Self> {
        // v2 includes the base revision and staged blob IDs. NUL delimiters
        // keep whitespace, quotes and literal arrows in filenames intact.
        let raw = super::verify::capture(
            super::git_command(repo)?.args([
                "-c",
                "core.fsmonitor=false",
                "status",
                "--porcelain=v2",
                "--branch",
                "-z",
                "--no-renames",
                "-uall",
                "--",
                ".",
                ":!*__pycache__*",
                ":!*.pyc",
            ]),
            std::time::Duration::from_secs(5),
            16 * 1024 * 1024,
        )?;
        let (mut head, mut entries) = (None, Vec::new());
        for record in std::str::from_utf8(&raw).ok()?.split_terminator('\0') {
            if let Some(oid) = record.strip_prefix("# branch.oid ") {
                head = Some(oid.to_string());
            } else if let Some(file) = record.strip_prefix("? ") {
                entries.push(("??".into(), file.to_string()));
            } else if record.starts_with("1 ") || record.starts_with("u ") {
                let mut fields = record.splitn(if record.starts_with("1 ") { 9 } else { 11 }, ' ');
                fields.next()?;
                let code = fields.next()?;
                let file = fields.last()?;
                entries.push((code.to_string(), file.to_string()));
            } else if !record.starts_with("# ") {
                return None;
            }
        }
        Some(Self {
            repo: repo.to_path_buf(),
            entries,
            head: head?,
            raw,
        })
    }
}

// Short local correlation IDs only. They are never used for authorization or to skip checks.
pub(super) fn id(value: impl Hash) -> String {
    let mut hash = DefaultHasher::new();
    value.hash(&mut hash);
    format!("{:016x}", hash.finish())
}

fn hash_path(path: &Path, hash: &mut DefaultHasher) -> io::Result<()> {
    let meta = match path.symlink_metadata() {
        Ok(meta) => meta,
        Err(e) if e.kind() == io::ErrorKind::NotFound => {
            "absent".hash(hash);
            return Ok(());
        }
        Err(e) => return Err(e),
    };
    meta.file_type().hash(hash);
    #[cfg(unix)]
    std::os::unix::fs::PermissionsExt::mode(&meta.permissions()).hash(hash);
    meta.len().hash(hash);
    if meta.is_symlink() {
        fs::read_link(path)?.hash(hash);
    } else if meta.is_file() {
        let mut file = fs::File::open(path)?;
        let mut buf = [0; 32768];
        loop {
            let n = file.read(&mut buf)?;
            if n == 0 {
                break;
            }
            hash.write(&buf[..n]);
        }
    } else {
        return Err(io::ErrorKind::InvalidData.into());
    }
    Ok(())
}
