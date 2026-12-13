use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct WorktreeInfo {
    pub path: PathBuf,
    pub branch: Option<String>,
    pub head: String,
    pub bare: bool,
    pub locked: bool,
    pub prunable: bool,
    pub dirty: bool,
    pub changed_files: usize,
    pub is_main: bool,
    pub managed_by_harness: bool,
}

/// Sanitize a branch name into a filesystem-safe worktree directory slug.
pub fn sanitize_branch_slug(branch: &str) -> Result<String, String> {
    let trimmed = branch.trim();
    if trimmed.is_empty() {
        return Err("branch name cannot be empty".to_string());
    }
    if trimmed.contains('\0')
        || trimmed.contains('\\')
        || trimmed.contains("..")
        || trimmed.chars().any(char::is_whitespace)
        || trimmed.starts_with('/')
        || trimmed.ends_with('/')
        || trimmed == "."
    {
        return Err(format!("invalid branch name for worktree: {branch:?}"));
    }

    let slug = trimmed.replace('/', "-");
    if slug.is_empty() || slug == "." || slug == ".." {
        return Err(format!("invalid branch slug derived from {branch:?}"));
    }
    Ok(slug)
}

fn git_repo_root(dir: &Path) -> Result<PathBuf, String> {
    let out = Command::new("git")
        .args(["-C"])
        .arg(dir)
        .args(["rev-parse", "--show-toplevel"])
        .output()
        .map_err(|e| format!("failed to run git rev-parse: {e}"))?;
    if !out.status.success() {
        let stderr = String::from_utf8_lossy(&out.stderr);
        return Err(format!("not inside a git repository: {}", stderr.trim()));
    }
    let raw = String::from_utf8_lossy(&out.stdout).trim().to_string();
    let path = PathBuf::from(&raw);
    Ok(std::fs::canonicalize(&path).unwrap_or(path))
}

fn local_branch_exists(repo_root: &Path, branch: &str) -> bool {
    let ref_name = format!("refs/heads/{branch}");
    Command::new("git")
        .args(["-C"])
        .arg(repo_root)
        .args(["show-ref", "--verify", "--quiet", &ref_name])
        .status()
        .map(|s| s.success())
        .unwrap_or(false)
}

/// Create an isolated worktree under `<repo_parent>/<repo_name>-wt/<slug>`.
pub fn create_worktree(
    repo_dir: &Path,
    branch: &str,
    base: Option<&str>,
    profile: Option<&str>,
    launch: bool,
) -> Result<PathBuf, String> {
    let slug = sanitize_branch_slug(branch)?;
    let repo_root = git_repo_root(repo_dir)?;
    let repo_name = repo_root
        .file_name()
        .and_then(|n| n.to_str())
        .ok_or_else(|| format!("cannot determine repo name from {}", repo_root.display()))?;
    let parent = repo_root.parent().ok_or_else(|| {
        format!(
            "cannot determine parent directory of {}",
            repo_root.display()
        )
    })?;

    let wt_container = parent.join(format!("{repo_name}-wt"));
    let wt_path = wt_container.join(&slug);

    if wt_path.exists() {
        return Err(format!(
            "worktree target path already exists: {}",
            wt_path.display()
        ));
    }

    std::fs::create_dir_all(&wt_container).map_err(|e| {
        format!(
            "failed to create worktree container {}: {e}",
            wt_container.display()
        )
    })?;

    let mut cmd = Command::new("git");
    cmd.arg("-C").arg(&repo_root).args(["worktree", "add"]);

    if local_branch_exists(&repo_root, branch) {
        if base.is_some() {
            return Err(format!(
                "branch '{branch}' already exists locally; omit --base to check out the existing branch"
            ));
        }
        cmd.arg(&wt_path).arg(branch);
    } else {
        cmd.arg("-b").arg(branch).arg(&wt_path);
        if let Some(base_ref) = base {
            cmd.arg(base_ref);
        }
    }

    let out = cmd
        .output()
        .map_err(|e| format!("failed to execute git worktree add: {e}"))?;
    if !out.status.success() {
        let stderr = String::from_utf8_lossy(&out.stderr);
        return Err(format!("git worktree add failed: {}", stderr.trim()));
    }

    let canonical_wt = std::fs::canonicalize(&wt_path).unwrap_or(wt_path);

    if launch {
        let mut codex_cmd = Command::new("codex");
        codex_cmd.current_dir(&canonical_wt);
        if let Some(prof) = profile {
            codex_cmd.args(["-p", prof]);
        }
        codex_cmd
            .stdin(Stdio::inherit())
            .stdout(Stdio::inherit())
            .stderr(Stdio::inherit());
        let status = codex_cmd
            .status()
            .map_err(|e| format!("failed to launch codex in {}: {e}", canonical_wt.display()))?;
        if !status.success() {
            return Err(format!(
                "codex exited with status {} in {}",
                status.code().unwrap_or(1),
                canonical_wt.display()
            ));
        }
    }

    Ok(canonical_wt)
}

/// List all worktrees in the git repository containing `repo_dir`.
pub fn list_worktrees(repo_dir: &Path) -> Result<Vec<WorktreeInfo>, String> {
    let repo_root = git_repo_root(repo_dir)?;
    let out = Command::new("git")
        .arg("-C")
        .arg(&repo_root)
        .args(["worktree", "list", "--porcelain"])
        .output()
        .map_err(|e| format!("failed to run git worktree list: {e}"))?;

    if !out.status.success() {
        let stderr = String::from_utf8_lossy(&out.stderr);
        return Err(format!("git worktree list failed: {}", stderr.trim()));
    }

    let text = String::from_utf8_lossy(&out.stdout);
    let mut results = Vec::new();
    for (idx, block) in text.split("\n\n").enumerate() {
        let block = block.trim();
        if block.is_empty() {
            continue;
        }
        let mut path: Option<PathBuf> = None;
        let mut head = String::new();
        let mut branch: Option<String> = None;
        let mut bare = false;
        let mut locked = false;
        let mut prunable = false;

        for line in block.lines() {
            if let Some(rest) = line.strip_prefix("worktree ") {
                let p = PathBuf::from(rest.trim());
                path = Some(std::fs::canonicalize(&p).unwrap_or(p));
            } else if let Some(rest) = line.strip_prefix("HEAD ") {
                head = rest.trim().to_string();
            } else if let Some(rest) = line.strip_prefix("branch ") {
                let b = rest.trim();
                branch = Some(b.strip_prefix("refs/heads/").unwrap_or(b).to_string());
            } else if line == "bare" {
                bare = true;
            } else if line == "locked" || line.starts_with("locked ") {
                locked = true;
            } else if line == "prunable" || line.starts_with("prunable ") {
                prunable = true;
            }
        }

        let Some(wt_path) = path else {
            continue;
        };

        let (dirty, changed_files) = if !bare && wt_path.exists() {
            worktree_dirty_status(&wt_path)
        } else {
            (false, 0)
        };

        let managed_by_harness = wt_path
            .parent()
            .and_then(|p| p.file_name())
            .and_then(|n| n.to_str())
            .map(|s| s.ends_with("-wt"))
            .unwrap_or(false);

        results.push(WorktreeInfo {
            path: wt_path,
            branch,
            head,
            bare,
            locked,
            prunable,
            dirty,
            changed_files,
            is_main: idx == 0,
            managed_by_harness,
        });
    }

    Ok(results)
}

fn worktree_dirty_status(wt_path: &Path) -> (bool, usize) {
    let Ok(out) = Command::new("git")
        .arg("-C")
        .arg(wt_path)
        .args(["status", "--porcelain"])
        .output()
    else {
        return (false, 0);
    };
    if !out.status.success() {
        return (false, 0);
    }
    let count = String::from_utf8_lossy(&out.stdout)
        .lines()
        .filter(|l| !l.trim().is_empty())
        .count();
    (count > 0, count)
}

fn is_branch_merged(main_wt_path: &Path, branch: &str) -> Result<bool, String> {
    let status = Command::new("git")
        .arg("-C")
        .arg(main_wt_path)
        .args(["merge-base", "--is-ancestor", branch, "HEAD"])
        .status()
        .map_err(|e| format!("failed to check merge status for '{branch}': {e}"))?;
    if status.success() {
        return Ok(true);
    }

    for default_ref in ["main", "master"] {
        let has_ref = Command::new("git")
            .arg("-C")
            .arg(main_wt_path)
            .args([
                "show-ref",
                "--verify",
                "--quiet",
                &format!("refs/heads/{default_ref}"),
            ])
            .status()
            .map(|s| s.success())
            .unwrap_or(false);
        if has_ref {
            let merged_into_default = Command::new("git")
                .arg("-C")
                .arg(main_wt_path)
                .args(["merge-base", "--is-ancestor", branch, default_ref])
                .status()
                .map(|s| s.success())
                .unwrap_or(false);
            if merged_into_default {
                return Ok(true);
            }
        }
    }

    Ok(false)
}

/// Safely remove a worktree by branch name or directory slug.
/// Refuses dirty or unmerged worktrees unless `force_dirty` is true.
pub fn clean_worktree(repo_dir: &Path, branch: &str, force_dirty: bool) -> Result<PathBuf, String> {
    let repo_root = git_repo_root(repo_dir)?;
    let worktrees = list_worktrees(&repo_root)?;
    let main_wt = worktrees
        .iter()
        .find(|w| w.is_main)
        .ok_or_else(|| "cannot locate main worktree".to_string())?;

    let slug = sanitize_branch_slug(branch).ok();
    let target = worktrees
        .iter()
        .find(|w| {
            w.branch.as_deref() == Some(branch)
                || slug
                    .as_deref()
                    .map(|s| w.path.file_name().and_then(|n| n.to_str()) == Some(s))
                    .unwrap_or(false)
        })
        .ok_or_else(|| format!("no worktree found matching '{branch}'"))?;

    if target.is_main {
        return Err(format!(
            "refusing to remove main worktree at {}",
            target.path.display()
        ));
    }

    if !force_dirty {
        if target.dirty {
            return Err(format!(
                "refusing to clean dirty worktree at {} ({} uncommitted change(s)); pass --force-dirty to override",
                target.path.display(),
                target.changed_files
            ));
        }
        if let Some(ref br) = target.branch {
            if !is_branch_merged(&main_wt.path, br)? {
                return Err(format!(
                    "refusing to clean worktree with unmerged branch '{br}' at {}; merge first or pass --force-dirty",
                    target.path.display()
                ));
            }
        }
    }

    let mut remove_cmd = Command::new("git");
    remove_cmd
        .arg("-C")
        .arg(&main_wt.path)
        .args(["worktree", "remove"]);
    if force_dirty {
        remove_cmd.arg("--force");
    }
    remove_cmd.arg(&target.path);

    let out = remove_cmd
        .output()
        .map_err(|e| format!("failed to run git worktree remove: {e}"))?;
    if !out.status.success() {
        let stderr = String::from_utf8_lossy(&out.stderr);
        return Err(format!("git worktree remove failed: {}", stderr.trim()));
    }

    // Safely delete the local branch only if Git confirms it is merged (-d).
    if let Some(ref br) = target.branch {
        let _ = Command::new("git")
            .arg("-C")
            .arg(&main_wt.path)
            .args(["branch", "-d", br])
            .output();
    }

    Ok(target.path.clone())
}

pub fn cmd_create(branch: &str, base: Option<&str>, profile: Option<&str>, launch: bool) -> i32 {
    let cwd = match std::env::current_dir() {
        Ok(d) => d,
        Err(e) => {
            eprintln!("codex-harness worktree create: failed to read cwd: {e}");
            return 1;
        }
    };
    match create_worktree(&cwd, branch, base, profile, launch) {
        Ok(path) => {
            println!(
                "Created worktree for branch '{branch}' at {}",
                path.display()
            );
            if !launch {
                if let Some(p) = profile {
                    println!("Next: cd {} && codex -p {p}", path.display());
                } else {
                    println!("Next: cd {} && codex", path.display());
                }
            }
            0
        }
        Err(e) => {
            eprintln!("codex-harness worktree create: {e}");
            1
        }
    }
}

pub fn cmd_list(json: bool) -> i32 {
    let cwd = match std::env::current_dir() {
        Ok(d) => d,
        Err(e) => {
            eprintln!("codex-harness worktree list: failed to read cwd: {e}");
            return 1;
        }
    };
    match list_worktrees(&cwd) {
        Ok(items) => {
            if json {
                match serde_json::to_string_pretty(&items) {
                    Ok(out) => println!("{out}"),
                    Err(e) => {
                        eprintln!("codex-harness worktree list: JSON error: {e}");
                        return 1;
                    }
                }
            } else {
                for wt in &items {
                    let branch = wt.branch.as_deref().unwrap_or("(detached)");
                    let state = if wt.dirty {
                        format!("dirty({})", wt.changed_files)
                    } else {
                        "clean".to_string()
                    };
                    let tag = if wt.is_main {
                        "main"
                    } else if wt.managed_by_harness {
                        "harness-wt"
                    } else {
                        "worktree"
                    };
                    println!("[{tag}] {branch} | {state} | {}", wt.path.display());
                }
            }
            0
        }
        Err(e) => {
            eprintln!("codex-harness worktree list: {e}");
            1
        }
    }
}

pub fn cmd_clean(branch: &str, force_dirty: bool) -> i32 {
    let cwd = match std::env::current_dir() {
        Ok(d) => d,
        Err(e) => {
            eprintln!("codex-harness worktree clean: failed to read cwd: {e}");
            return 1;
        }
    };
    match clean_worktree(&cwd, branch, force_dirty) {
        Ok(path) => {
            println!("Removed worktree at {}", path.display());
            0
        }
        Err(e) => {
            eprintln!("codex-harness worktree clean: {e}");
            1
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;
    use tempfile::TempDir;

    fn init_temp_repo() -> (TempDir, PathBuf) {
        let tmp = TempDir::new().unwrap();
        let repo = tmp.path().join("demo-repo");
        fs::create_dir_all(&repo).unwrap();

        let run = |args: &[&str]| {
            let out = Command::new("git")
                .arg("-C")
                .arg(&repo)
                .args(args)
                .output()
                .unwrap();
            assert!(
                out.status.success(),
                "git {:?} failed: {}",
                args,
                String::from_utf8_lossy(&out.stderr)
            );
        };

        run(&["init", "-b", "main"]);
        run(&["config", "user.name", "Test User"]);
        run(&["config", "user.email", "test@example.com"]);
        fs::write(repo.join("README.md"), "# demo\n").unwrap();
        run(&["add", "README.md"]);
        run(&["commit", "-m", "initial commit"]);

        let canonical = fs::canonicalize(&repo).unwrap();
        (tmp, canonical)
    }

    #[test]
    fn sanitize_branch_slug_rejects_traversal_and_converts_slashes() {
        assert_eq!(sanitize_branch_slug("feat/auth").unwrap(), "feat-auth");
        assert!(sanitize_branch_slug("").is_err());
        assert!(sanitize_branch_slug("../oops").is_err());
        assert!(sanitize_branch_slug("feat/../../etc").is_err());
        assert!(sanitize_branch_slug("bad branch").is_err());
    }

    #[test]
    fn create_list_and_clean_protects_dirty_and_unmerged() {
        let (_tmp, repo) = init_temp_repo();

        let wt_path = create_worktree(&repo, "feat/test-wt", Some("main"), None, false).unwrap();
        assert!(wt_path.ends_with("demo-repo-wt/feat-test-wt"));
        assert!(wt_path.join("README.md").exists());

        let list = list_worktrees(&repo).unwrap();
        assert_eq!(list.len(), 2);
        let wt_entry = list
            .iter()
            .find(|w| w.branch.as_deref() == Some("feat/test-wt"))
            .unwrap();
        assert!(!wt_entry.dirty);
        assert!(wt_entry.managed_by_harness);

        // Dirty file blocks clean without --force-dirty
        fs::write(wt_path.join("dirty.txt"), "wip").unwrap();
        let err_dirty = clean_worktree(&repo, "feat/test-wt", false).unwrap_err();
        assert!(err_dirty.contains("dirty"));

        // Clean file, add an unmerged commit -> blocks clean without --force-dirty
        fs::remove_file(wt_path.join("dirty.txt")).unwrap();
        fs::write(wt_path.join("feature.txt"), "new commit").unwrap();
        assert!(Command::new("git")
            .arg("-C")
            .arg(&wt_path)
            .args(["add", "feature.txt"])
            .status()
            .unwrap()
            .success());
        assert!(Command::new("git")
            .arg("-C")
            .arg(&wt_path)
            .args(["commit", "-m", "unmerged work"])
            .status()
            .unwrap()
            .success());

        let err_unmerged = clean_worktree(&repo, "feat/test-wt", false).unwrap_err();
        assert!(err_unmerged.contains("unmerged"));

        // Force dirty overrides and removes worktree
        let removed = clean_worktree(&repo, "feat/test-wt", true).unwrap();
        assert_eq!(removed, wt_path);
        assert!(!wt_path.exists());
    }

    #[test]
    fn clean_allows_merged_clean_worktree_and_refuses_main() {
        let (_tmp, repo) = init_temp_repo();
        let err_main = clean_worktree(&repo, "main", true).unwrap_err();
        assert!(err_main.contains("main worktree"));

        let wt_path = create_worktree(&repo, "feat/clean-ok", Some("main"), None, false).unwrap();
        let removed = clean_worktree(&repo, "feat/clean-ok", false).unwrap();
        assert_eq!(removed, wt_path);
        assert!(!wt_path.exists());
    }
}
