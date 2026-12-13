# Consolidate duplicate implementations

- Compare callers, data sources, filtering, joins, grouping, ordering, access boundaries and empty results. Confirm equivalent outputs before sharing code. Preserve meaningful differences.
- Start with a reversible slice. Route one caller through the shared implementation and compare it with the old path. Keep rollback available until equivalence is proven.
- Retain contract tests. Turn hidden requirements in implementation-specific tests into observable assertions before requesting approval to retire obsolete tests.
- Remove the old path only after checking remaining consumers and passing the agreed checks. Measure duplicated work removed and any performance change. Line counts alone cannot establish correctness or simplicity.
- When resuming a migration, check the current diff and any existing migration record before choosing the next slice.
