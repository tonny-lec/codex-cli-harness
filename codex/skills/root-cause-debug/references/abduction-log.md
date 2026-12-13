# Abduction & Falsification Log

Use this structure when debugging non-obvious failures:

- **Observed Symptom**: `<exact error, exit code, failing test>`
- **Minimal Repro Command**: `<command>`

| # | Hypothesis | Prediction if True | Diagnostic Test / Evidence | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| H1 | ... | ... | ... | Ruled out / Confirmed |
| H2 | ... | ... | ... | Ruled out / Confirmed |

- **Confirmed Root Cause**: `<exact file:line and mechanism>`
- **Regression Test Added**: `<test name and command>`
