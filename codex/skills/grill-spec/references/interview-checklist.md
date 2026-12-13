# Spec Interview Checklist

Walk through applicable dimensions top-down; skip dimensions genuinely irrelevant to the task:

1. **Scope & Non-Goals**
   - Who is the actor/caller and what is explicitly excluded?
   - Backward compatibility requirements or breaking changes allowed?
2. **State, Ownership & Data Model**
   - Source of truth, persistence format, migration path, and concurrency/idempotency rules.
3. **Failure Modes & Boundaries**
   - Invalid/untrusted inputs, missing dependencies, timeouts, partial failures, fail-open vs fail-closed.
4. **Security & Privacy**
   - Auth/authz boundaries, secret handling, PII redaction, filesystem/network permissions.
5. **Observability & Verification**
   - Logs/metrics/events needed, and exact commands or tests that prove the contract holds.
