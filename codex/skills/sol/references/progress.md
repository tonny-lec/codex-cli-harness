# Parent progress

One opaque ID per goal. Show owners and dependencies once via native plan or short list. Track coordination and Sol's proposed technical steps separately. Bind technical planning to a Sol study. Never use a parent step to complete it. No live chat refresh.

`track ID --revision 0` reads stdin JSON. Use brief non-sensitive labels.

```json
{"goal":"検索","constraints":["権限を維持"],"steps":[
 {"id":"scope","name":"要件","check":"境界値を定義","state":"running"},
 {"id":"api","name":"検索API","kind":"run","after":["scope"],"check":"回帰と対照が合格"},
 {"id":"audit","name":"レビュー","kind":"review","after":["api"],"check":"指摘を解消"},
 {"id":"ship","name":"統合","kind":"apply","after":["audit"],"check":"全体検証が合格"}]}
```

- Patch changed fields at returned work revision. For parent steps (default) use actual proof, e.g. `{"steps":[{"id":"scope","state":"done","proof":"spec-1"}]}`. Use `draft`, `decision`, `failed`, `interrupted`, `stale`, `skipped` or `cancelled` as needed. Revise `check` and `after`, list deleted IDs in `remove`. Reassess invalidations. Changing goal, constraints or decisions invalidates prior evidence.
- After prerequisites and preview bind each study, compare, run, verify or review **before launch**. Reuse matching cases. Supply exact request ID and Sol revision, e.g. `{"steps":[{"id":"api","case":"C","request":"Q","at":3,"state":"approval"}]}`. Bind apply with case and `run` only before application. Split parallel jobs and join via `after`. Never mark Sol done. Plans grant no consent.
- Default to compact. Add `--summary`, `--step KEY` or `--since CURSOR` from track as needed. After restart or compaction reconcile `resume ID --work` with goal, inputs and original approvals. Only after confirming an intentional Git move send `{"adopt_head":"HASH"}` alone using `current_head` from JSON to clear old evidence. After verified application and final inspection record `{"finish":"report-1"}` with actual proof.
