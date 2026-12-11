# Repository selection criteria, version 1 (frozen before the feasibility probe)

Recorded: 2026-11-12, before `extension_v2/src/probe_repositories.py` was run.
Changes after this date must be recorded as version 2 with a reason; version 1 stays unchanged.

| ID | Criterion | Operationalisation | Source |
|---|---|---|---|
| K1 | Public, active, original | `private=false`, `archived=false`, `fork=false` | Search repositories API |
| K2 | Uses GitHub Issues | `has_issues=true` **and** K4 satisfied (proves Issues is the actual tracker, not a redirect to Jira/Bugzilla) | Search API |
| K3 | Unambiguous language | GitHub `language` field equals the target stratum (Python, JavaScript or TypeScript, Java, C++, Go, Rust) | Search repositories API |
| K4 | Enough issues in the cohort window | ≥ 150 issues (not PRs, any state) created 2024-01-01..2024-12-31 | Search issues API `total_count` |
| K5 | Enough closed issues | ≥ 100 of the K4 issues closed at probe time | Search issues API |
| K6 | Timeline available | Timeline endpoint returns HTTP 200 for a sampled issue | REST timeline |
| K7 | Recent activity | `pushed_at` ≥ 2026-05-12 (six months before the probe) | Search repositories API |
| K8 | Software project | Library, framework, language, tool or application; not a list, book, tutorial or mirror. Manual decision, reason recorded | Manual |

Not used as criteria (because they would condition on outcomes): closure rate, lifetime, closure-reason shares, label usage, bot activity.
These are recorded only as descriptive feasibility indicators.
