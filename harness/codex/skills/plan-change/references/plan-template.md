# Two-Layer Change Plan Template

## Layer 1: Judgment Brief (Plain-Terms Review)
- **Core Decision & Why**:
- **Rejected Alternatives**:
- **Assumptions**:
- **Blast Radius / Risk Level**:

## Layer 2: Execution Spec
### 1. Objective & Acceptance Criteria
- [ ] Criterion 1 (observable command/output)
- [ ] Criterion 2 (observable command/output)

### 2. Scope Contract & Boundaries
- **Allowed Paths (`allowed_paths`)**:
- **Locked Files / Invariants (`locked_files` — must not change)**:
- **Callers / Consumers Checked**:
- **Non-Goals (explicitly untouched)**:

### 3. Planned Edits
| File | Change Summary | Risk / Notes |
| :--- | :--- | :--- |
| `path/to/file` | ... | ... |

### 4. Verification Contract (Non-Empty)
- Fast loop: `<command>`
- Full verification: `./.codex/verify.sh --full` (or repo suite)

### 5. Rollback Strategy
- Revert unit / config fallback:
