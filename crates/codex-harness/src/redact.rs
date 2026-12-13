use regex::Regex;
use std::sync::OnceLock;

const REDACTED: &str = "[REDACTED]";

fn builtin_redactors() -> &'static [(Regex, &'static str)] {
    static BUILTINS: OnceLock<Vec<(Regex, &'static str)>> = OnceLock::new();
    BUILTINS.get_or_init(|| {
        vec![
            (
                Regex::new(r"(?i)\b(authorization\s*:\s*(?:bearer|basic)\s+)\S+").unwrap(),
                "${1}[REDACTED]",
            ),
            (
                Regex::new(
                    r"(?i)([?&](?:token|api_key|apikey|secret|password|passwd|auth|access_token|refresh_token|client_secret)=)[^&\s\x22']+",
                )
                .unwrap(),
                "${1}[REDACTED]",
            ),
            (
                Regex::new(
                    r"\b([A-Z0-9_]*(?:API_KEY|SECRET_KEY|ACCESS_KEY|AUTH_TOKEN|GITHUB_TOKEN|GH_TOKEN|PASSWORD|PRIVATE_KEY|TOKEN)=)[^\s\x22']+",
                )
                .unwrap(),
                "${1}[REDACTED]",
            ),
        ]
    })
}

/// Redact secrets matching policy regexes as well as common auth headers, query params,
/// and sensitive environment variable assignments.
pub fn redact_text(input: &str, regexes: &[String]) -> String {
    let mut out = input.to_string();
    for pat in regexes {
        if let Ok(re) = Regex::new(pat) {
            out = re.replace_all(&out, REDACTED).into_owned();
        }
    }
    for (re, replacement) in builtin_redactors() {
        out = re.replace_all(&out, *replacement).into_owned();
    }
    out
}

/// Scan `input` against `regexes` and return a safe, redacted match summary if any matches.
/// Never returns the raw secret value.
pub fn find_secret_match(input: &str, regexes: &[String]) -> Option<String> {
    for pat in regexes {
        if let Ok(re) = Regex::new(pat) {
            if let Some(m) = re.find(input) {
                let raw = m.as_str();
                let preview = mask_preview(raw);
                return Some(format!("matched secret pattern `{pat}` ({preview})"));
            }
        }
    }
    None
}

fn mask_preview(secret: &str) -> String {
    let mut chars = secret.chars();
    let prefix: String = chars.by_ref().take(4).collect();
    if chars.next().is_some() {
        format!("{prefix}...[REDACTED]")
    } else {
        REDACTED.to_string()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn default_regexes() -> Vec<String> {
        vec![
            "sk-[A-Za-z0-9]{20,}".to_string(),
            "ghp_[A-Za-z0-9]{30,}".to_string(),
            "github_pat_[A-Za-z0-9_]{20,}".to_string(),
            "AKIA[0-9A-Z]{16}".to_string(),
            "-----BEGIN (RSA|EC|OPENSSH|PRIVATE) KEY-----".to_string(),
        ]
    }

    #[test]
    fn redacts_api_keys_pem_headers_and_query_params() {
        let regexes = default_regexes();
        let input = concat!(
            "OPENAI_API_KEY=sk-AbCdEfGhIjKlMnOpQrStUvWx ",
            "ghp_12345678901234567890123456789012 ",
            "AKIA1234567890ABCDEF ",
            "https://example.com/cb?token=secret123&ok=1 ",
            "Authorization: Bearer topsecretjwt ",
            "-----BEGIN PRIVATE KEY-----"
        );

        let redacted = redact_text(input, &regexes);
        assert!(!redacted.contains("sk-AbCdEfGhIjKlMnOpQrStUvWx"));
        assert!(!redacted.contains("ghp_12345678901234567890123456789012"));
        assert!(!redacted.contains("AKIA1234567890ABCDEF"));
        assert!(!redacted.contains("secret123"));
        assert!(!redacted.contains("topsecretjwt"));
        assert!(!redacted.contains("-----BEGIN PRIVATE KEY-----"));
        assert!(redacted.contains("[REDACTED]"));
        assert!(redacted.contains("ok=1"));
    }

    #[test]
    fn find_secret_match_detects_secrets_without_exposing_raw_value() {
        let regexes = default_regexes();
        let secret = "sk-SuperSecretKeyValue1234567890";
        let hit = find_secret_match(&format!("use {secret}"), &regexes);
        assert!(hit.is_some());
        let msg = hit.unwrap();
        assert!(!msg.contains(secret));
        assert!(msg.contains("[REDACTED]"));

        assert!(find_secret_match("normal prompt about cargo test", &regexes).is_none());
    }

    #[test]
    fn handles_invalid_regex_gracefully() {
        let regexes = vec!["[broken(".to_string(), "sk-[A-Za-z0-9]{20,}".to_string()];
        let out = redact_text("key sk-12345678901234567890", &regexes);
        assert_eq!(out, "key [REDACTED]");
    }
}
