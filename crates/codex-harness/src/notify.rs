use std::env;
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

/// Send an OS notification (macOS `terminal-notifier` / `osascript`, Linux `notify-send`).
/// Fail-open: returns `false` without panicking or failing the caller when unavailable.
pub fn send_notification(title: &str, body: &str) -> bool {
    #[cfg(target_os = "macos")]
    {
        if let Some(bin) = find_in_path("terminal-notifier") {
            let mut cmd = Command::new(bin);
            cmd.args(["-title", title, "-message", body])
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null());
            if run_with_timeout(cmd, Duration::from_secs(2)) {
                return true;
            }
        }
        if let Some(bin) = find_in_path("osascript").or_else(|| {
            let p = std::path::Path::new("/usr/bin/osascript");
            p.exists().then(|| p.to_path_buf())
        }) {
            let mut cmd = Command::new(bin);
            cmd.args([
                "-e",
                "on run argv",
                "-e",
                "display notification (item 2 of argv) with title (item 1 of argv)",
                "-e",
                "end run",
                "--",
                title,
                body,
            ])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());
            return run_with_timeout(cmd, Duration::from_secs(2));
        }
        false
    }

    #[cfg(target_os = "linux")]
    {
        if let Some(bin) = find_in_path("notify-send") {
            let mut cmd = Command::new(bin);
            cmd.args(["--", title, body])
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null());
            return run_with_timeout(cmd, Duration::from_secs(2));
        }
        false
    }

    #[cfg(not(any(target_os = "macos", target_os = "linux")))]
    {
        let _ = (title, body);
        false
    }
}

fn find_in_path(name: &str) -> Option<PathBuf> {
    let path_var = env::var_os("PATH")?;
    for dir in env::split_paths(&path_var) {
        let candidate = dir.join(name);
        if candidate.is_file() {
            return Some(candidate);
        }
    }
    None
}

fn run_with_timeout(mut cmd: Command, timeout: Duration) -> bool {
    let Ok(mut child) = cmd.spawn() else {
        return false;
    };
    let deadline = Instant::now() + timeout;
    loop {
        match child.try_wait() {
            Ok(Some(status)) => return status.success(),
            Ok(None) => {
                if Instant::now() >= deadline {
                    let _ = child.kill();
                    let _ = child.wait();
                    return false;
                }
                thread::sleep(Duration::from_millis(25));
            }
            Err(_) => return false,
        }
    }
}
