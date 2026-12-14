use crate::redact;
use std::io::{self, Read};
use std::path::Path;
use std::process::{Child, Command, ExitStatus, Stdio};
use std::sync::mpsc::{sync_channel, RecvTimeoutError, SyncSender};
use std::thread;
use std::time::{Duration, Instant};

#[derive(Default)]
pub(super) struct VerifyRunResult {
    pub(super) passed: bool,
    pub(super) timed_out: bool,
    pub(super) unconfigured: bool,
    pub(super) output_tail: String,
}

pub(super) fn run_verify_script(
    script: &Path,
    repo_root: &Path,
    timeout: Duration,
    secret_regexes: &[String],
) -> VerifyRunResult {
    let spawn = |cmd: &mut Command| {
        #[cfg(unix)]
        std::os::unix::process::CommandExt::process_group(cmd, 0);
        cmd.arg("--fast")
            .current_dir(repo_root)
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
    };
    let started = Instant::now();
    let mut child = match spawn(&mut Command::new(script)).or_else(|err| {
        // Preserve the documented fallback for a plain script without executable bits.
        // A denied executable (e.g. on a noexec volume) must stay denied.
        if err.kind() == io::ErrorKind::PermissionDenied
            && script.is_file()
            && !script.is_symlink()
            && !crate::validate::is_executable(script)
        {
            spawn(Command::new("/bin/bash").arg(script))
        } else {
            Err(err)
        }
    }) {
        Ok(child) => child,
        Err(err) => {
            return VerifyRunResult {
                output_tail: format!("Failed to execute verification script: {}", err.kind()),
                ..Default::default()
            }
        }
    };

    let mut tails = [Tail::default(), Tail::default()];
    let status = collect(&mut child, &mut tails, started, timeout, 16 * 1024);
    let mut cleanup_warning = "";
    if status.is_err() && !terminate(&mut child) {
        cleanup_warning = "\nCould not confirm verification process group termination.";
    }
    let passed = status.as_ref().is_ok_and(ExitStatus::success);
    let timed_out = matches!(&status, Err(e) if e.kind() == io::ErrorKind::TimedOut);
    let output = format!("{}\n{}", tails[0].text(), tails[1].text());
    let unconfigured = matches!(&status, Ok(s) if s.code() == Some(78))
        && output.contains("CODEX_VERIFY_UNCONFIGURED");
    let redacted = redact::redact_text(&output, secret_regexes);
    let mut lines: Vec<_> = redacted
        .lines()
        .rev()
        .map(str::trim_end)
        .filter(|line| !line.is_empty())
        .take(20)
        .collect();
    lines.reverse();
    let mut detail = lines.join("\n");
    detail = detail
        .chars()
        .skip(detail.chars().count().saturating_sub(1200))
        .collect();
    let output_tail = if timed_out {
        format!("Timed out after {}s.\n{detail}", timeout.as_secs())
    } else if let Err(e) = &status {
        format!("Verification process error: {}", e.kind())
    } else if detail.is_empty() && !passed {
        "Verification failed without output.".into()
    } else {
        detail
    };
    VerifyRunResult {
        passed,
        timed_out,
        unconfigured,
        output_tail: output_tail + cleanup_warning,
    }
}

fn terminate(child: &mut Child) -> bool {
    // The leader hasn't been reaped, so its PID cannot be reused for another group.
    #[cfg(unix)]
    let group = Command::new("/bin/kill")
        .args(["-KILL", "--", &format!("-{}", child.id())])
        .stderr(Stdio::null())
        .status()
        .is_ok_and(|exit| exit.success());
    #[cfg(not(unix))]
    let group = true;
    (child.kill().is_ok() || matches!(child.try_wait(), Ok(Some(_))))
        && child.wait().is_ok()
        && group
}

/// Metadata must be complete. A timeout, truncated stdout or failure gives no evidence.
pub(crate) fn capture(cmd: &mut Command, timeout: Duration, limit: usize) -> Option<Vec<u8>> {
    let (status, bytes) = capture_output(cmd, timeout, limit)?;
    status.success().then_some(bytes)
}

pub(crate) fn capture_output(
    cmd: &mut Command,
    timeout: Duration,
    limit: usize,
) -> Option<(ExitStatus, Vec<u8>)> {
    #[cfg(unix)]
    std::os::unix::process::CommandExt::process_group(cmd, 0);
    let started = Instant::now();
    let mut child = cmd
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .ok()?;
    let mut tails = [Tail::default(), Tail::default()];
    let status = collect(&mut child, &mut tails, started, timeout, limit);
    if status.is_err() {
        terminate(&mut child);
    }
    let [stdout, _] = tails;
    (!stdout.truncated).then_some((status.ok()?, stdout.bytes))
}

type Chunk = io::Result<(usize, Vec<u8>)>;

fn drain(mut pipe: impl Read + Send + 'static, stream: usize, tx: SyncSender<Chunk>) {
    thread::spawn(move || {
        let mut buf = [0; 8192];
        loop {
            match pipe.read(&mut buf) {
                Ok(0) => break,
                Ok(n) => {
                    if tx.send(Ok((stream, buf[..n].to_vec()))).is_err() {
                        break;
                    }
                }
                Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
                Err(e) => {
                    let _ = tx.send(Err(e));
                    break;
                }
            }
        }
    });
}

fn collect(
    child: &mut Child,
    tails: &mut [Tail; 2],
    started: Instant,
    timeout: Duration,
    limit: usize,
) -> io::Result<ExitStatus> {
    // Bound both pipe queues and retained output. A descendant may keep either pipe open.
    let (tx, rx) = sync_channel(4);
    drain(child.stdout.take().unwrap(), 0, tx.clone());
    drain(child.stderr.take().unwrap(), 1, tx);
    let remaining = || {
        timeout
            .checked_sub(started.elapsed())
            .ok_or(io::ErrorKind::TimedOut)
    };
    loop {
        match rx.recv_timeout(remaining()?) {
            Ok(chunk) => {
                let (stream, data) = chunk?;
                tails[stream].append(&data, limit);
            }
            Err(RecvTimeoutError::Disconnected) => break,
            Err(RecvTimeoutError::Timeout) => return Err(io::ErrorKind::TimedOut.into()),
        }
    }
    loop {
        let budget = remaining()?;
        if let Some(status) = child.try_wait()? {
            return Ok(status);
        }
        thread::park_timeout(budget.min(Duration::from_millis(20)));
    }
}

#[derive(Default)]
struct Tail {
    bytes: Vec<u8>,
    truncated: bool,
}

impl Tail {
    fn append(&mut self, data: &[u8], limit: usize) {
        self.bytes.extend_from_slice(data);
        let excess = self.bytes.len().saturating_sub(limit);
        if excess > 0 {
            self.bytes.drain(..excess);
            self.truncated = true;
        }
    }

    fn text(&self) -> std::borrow::Cow<'_, str> {
        // Discard any partial first line that may have lost its secret prefix.
        let start = if self.truncated {
            self.bytes
                .iter()
                .position(|&b| b == b'\n')
                .map_or(self.bytes.len(), |n| n + 1)
        } else {
            0
        };
        String::from_utf8_lossy(&self.bytes[start..])
    }
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;
    use std::fs;

    fn run(body: &str, timeout: Duration) -> VerifyRunResult {
        let tmp = tempfile::tempdir().unwrap();
        let script = tmp.path().join("verify.sh");
        // A non-executable script exercises the bash fallback.
        fs::write(&script, body).unwrap();
        run_verify_script(&script, tmp.path(), timeout, &["sample-[0-9]+".into()])
    }

    #[test]
    fn metadata_rejects_timeouts_and_truncation() {
        let limit = Duration::from_secs(2);
        assert_eq!(
            capture(Command::new("/bin/sh").args(["-c", "printf ok"]), limit, 2),
            Some(b"ok".to_vec())
        );
        assert_eq!(
            capture(
                Command::new("/bin/sh").args(["-c", "printf not-ok"]),
                limit,
                2
            ),
            None
        );
        assert_eq!(
            capture(
                Command::new("/bin/sh").args(["-c", "printf partial; exec sleep 5"]),
                Duration::from_millis(150),
                32
            ),
            None
        );
    }

    #[test]
    fn unconfigured_requires_both_marker_and_status() {
        let timeout = Duration::from_secs(3);
        let marker = "echo CODEX_VERIFY_UNCONFIGURED >&2";
        assert!(run(&format!("{marker}; exit 78"), timeout).unconfigured);
        assert!(!run("exit 78", timeout).unconfigured);
        assert!(!run(&format!("{marker}; exit 1"), timeout).unconfigured);
        let ok = run("test \"$1\" = --fast", timeout);
        assert!(ok.passed && !ok.unconfigured && !ok.timed_out);
    }

    #[test]
    fn bounded_output_redacts_complete_lines_and_discards_partial_secrets() {
        let result = run(
            "printf 'TOKEN=%200000s' x | tr ' ' Z; echo; echo sample-12345; echo final >&2; exit 1",
            Duration::from_secs(3),
        );
        assert!(!result.passed && !result.timed_out);
        assert_eq!(result.output_tail, "[REDACTED]\nfinal");
    }

    #[test]
    fn closed_pipes_do_not_signal_process_success() {
        let result = run(
            "mkfifo input; exec 1>&- 2>&-; read -t 6 line <>input",
            Duration::from_secs(1),
        );
        assert!(result.timed_out && !result.passed);
        assert!(!result.output_tail.contains("Could not confirm"));
    }

    #[test]
    fn descendant_holding_a_pipe_cannot_extend_timeout() {
        let start = Instant::now();
        let result = run(
            "mkfifo input; (read -t 6 line <>input) & echo $!; exit 0",
            Duration::from_secs(1),
        );
        assert!(result.timed_out && !result.passed);
        let pid = result
            .output_tail
            .lines()
            .last()
            .unwrap()
            .parse::<u32>()
            .unwrap();
        // Give the system reaper time to remove the orphaned child.
        let reap_start = Instant::now();
        while Command::new("/bin/kill")
            .args(["-0", &pid.to_string()])
            .stderr(Stdio::null())
            .status()
            .unwrap()
            .success()
        {
            assert!(
                reap_start.elapsed() < Duration::from_secs(1),
                "descendant {pid} survived"
            );
        }
        assert!(start.elapsed() < Duration::from_secs(3));
    }
}
