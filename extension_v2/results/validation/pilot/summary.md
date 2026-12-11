# Validation report: dataset `pilot`

Generated 2026-11-13T09:28:06.390085Z by validate_dataset_v2.py. Nothing was corrected.

| check | severity | count | description |
|---|---|---:|---|
| S01:fmtlib/fmt | ok | 200 | sampled issues = min(200, frame 273) = 200 |
| S02:fmtlib/fmt | ok | 0 | Search total_count minus items returned (search index completeness) |
| S03:fmtlib/fmt | ok | 0 | Search returned incomplete_results=true |
| S04:fmtlib/fmt | ok | 0 | frame items dropped: duplicates 0, PRs 0, outside window 0 |
| S01:rust-lang/rust | ok | 200 | sampled issues = min(200, frame 5014) = 200 |
| S02:rust-lang/rust | ok | 0 | Search total_count minus items returned (search index completeness) |
| S03:rust-lang/rust | ok | 0 | Search returned incomplete_results=true |
| S04:rust-lang/rust | ok | 0 | frame items dropped: duplicates 0, PRs 0, outside window 0 |
| S05 | ok | 0 | duplicate (repository, number) in the frame |
| S06 | ok | 0 | sampled issue missing from the frame |
| S07 | ok | 0 | state in the Search frame differs from the live issue object (detail request benefit) |
| I01 | ok | 0 | duplicate (repository, number) among sampled issues |
| I02 | ok | 0 | issue object not retrievable (404/410) - kept in sample, flagged |
| I03 | ok | 0 | issue transferred to another repository after frame was built |
| I04 | ok | 0 | pull request in the sample |
| I05:issue_id | ok | 0 | missing required value: issue_id |
| I05:created_at | ok | 0 | missing required value: created_at |
| I05:state | ok | 0 | missing required value: state |
| I05:updated_at | ok | 0 | missing required value: updated_at |
| I06 | ok | 0 | created_at outside the cohort window |
| I07 | ok | 0 | closed issue without closed_at |
| I08 | ok | 0 | open issue with closed_at (closing date must not exist) |
| I09 | ok | 0 | closed issue with null state_reason |
| I10 | ok | 0 | closed issue with state_reason 'reopened' |
| I11 | info | 2 | open issue with non-null state_reason (expected 'reopened' only) |
| I12 | ok | 0 | closed_at before created_at |
| I13 | ok | 0 | updated_at before created_at |
| I14 | ok | 0 | updated_at after collection time |
| I15 | ok | 0 | primary lifetime (closed_at - created_at) missing for closed issue |
| I16 | ok | 0 | lifetime present for open issue (must be empty: censored) |
| I17 | ok | 0 | v1 control lifetime present for open issue (must be empty) |
| I18 | ok | 0 | negative lifetime |
| I19 | info | 7 | v1 control lifetime differs from primary lifetime by > 5 s |
| I20 | ok | 0 | closed issue whose closed_by could not be derived (null, not invented) |
| I21 | ok | 0 | closed_by from the timeline differs from the API issue object (pilot detail records) |
| I22 | info | 340 | closed issues with API closed_by available for comparison (sources: {'detail': 400}) |
| T01 | ok | 0 | issue retrieved but no stored timeline |
| T02 | ok | 0 | timeline not retrievable |
| T03 | info | 1 | timeline with more than one page (pagination exercised) |
| T04 | ok | 0 | duplicate event id within an issue |
| T05 | ok | 0 | identical event rows (all fields except position) |
| T06 | ok | 0 | timeline entries without any timestamp |
| T07 | warning | 1 | event before issue creation |
| T08 | info | 772 | events after closed_at of a closed issue (kept; excluded by analysis rule) |
| T09 | warning | 7 | last closed event differs from closed_at by > 5 s |
| T10 | ok | 0 | closed issue without a closed event in the timeline |
| T11 | warning | 9 | closed events minus reopened events != 1 for a closed issue |
| T12 | ok | 0 | open issue whose timeline ends in a closed state |
| T13 | ok | 0 | issue.comments != number of 'commented' timeline entries |
| T14 | info | 355 | issues with >= 2 events sharing a timestamp (1967 events) |
| T15 | info | 328 | closed events without state_reason field value |
| C01 | info | 7 | issues with a native issue type (type key present in 400/400) |
| C02 | ok | 0 | issue_type_* timeline event but no current type (type removed?) |
| L24 | info | 239 | issues open at 24 h (closed: 161, undetermined: 0, fallback rule used: 0) |
| L24F | ok | 0 | state at 24 h derived from closed_at fallback (no closed event) |
| L48 | info | 200 | issues open at 48 h (closed: 200, undetermined: 0, fallback rule used: 0) |
| L48F | ok | 0 | state at 48 h derived from closed_at fallback (no closed event) |
| R01 | info | 400 | per-issue detail requests in collector logs (876 requests in 2 logs; must be 0 when all issue records come from Search) |
| R02 | info | 1 | responses other than HTTP 200 (retried or recorded) |
| P01 | ok | 0 | columns that could hold logins/e-mails/bodies: [] |
| P02 | ok | 0 | files containing a GitHub token pattern |
| P03 | ok | 0 | raw records with login/email/body keys (must be 0 after minimisation) |
| P05 | ok | 0 | e-mail-like strings in processed CSVs and raw records (must be 0; titles are masked) |
| P04 | ok | 0 | stored bot logins not allowed by the current rules (type Bot, known_bot_logins, patterns ['\\[bot\\]$']); logins are not printed; distinct allowed logins stored: 10 |
