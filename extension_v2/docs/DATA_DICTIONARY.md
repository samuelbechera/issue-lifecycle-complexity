# Data dictionary: extension_v2 dataset

Applies to the outputs of `collect_issues_v2.py`, `collect_events_v2.py` and `build_processed_v2.py`.
`<dataset>` is `pilot` or `full`. All timestamps are UTC, ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`). Empty cell = value not available (never imputed).

## 0. Data layout and responsibilities

| Folder | Content | Written by |
|---|---|---|
| `data/feasibility/` | eligibility probe (phase 1), aggregated numbers only | `probe_repositories.py` |
| `data/raw/<dataset>/repositories/<owner>__<name>.json` | minimised repository metadata + languages | `collect_issues_v2.py` |
| `data/raw/<dataset>/frames/<repo>.jsonl` | cohort frame: one line per issue of the cohort | `collect_issues_v2.py` |
| `data/raw/<dataset>/frames/<repo>.meta.json` | search slices, total counts, dropped items, frame SHA-256 | `collect_issues_v2.py` |
| `data/raw/<dataset>/samples/<repo>.json` | random sample: seed string, method, sampled numbers | `collect_issues_v2.py` |
| `data/raw/<dataset>/issues/<repo>.jsonl` | one minimised issue record per sampled issue. Since decision A-P1 it is taken from the **Search item** (`source = search`); the pilot records come from the detail endpoint (`source = detail`). | `collect_issues_v2.py` |
| `data/raw/<dataset>/timelines/<repo>.jsonl` | one record per issue with all timeline pages, minimised events | `collect_events_v2.py` |
| `data/raw/<dataset>/runs/<run_id>.json` | run manifest: start/end, args, config, versions, statistics | both collectors |
| `data/raw/<dataset>/request_log/<run_id>.jsonl` | one line per HTTP request (no credentials) | both collectors |
| `data/processed/<dataset>/*.csv` | analysis tables (below) + `CHECKSUMS.sha256` | `build_processed_v2.py` |
| `results/validation/<dataset>/` | `checks.csv`, `anomalies.csv`, `summary.json`, `summary.md` | `validate_dataset_v2.py` |
| `results/redaction/<dataset>/redaction_log.json` | redaction of disallowed bot logins: counts and SHA-256 before/after, no logins | `redact_logins_v2.py` |

"Raw" here means *minimised raw*: the API responses are reduced to a whitelist of fields when they are received (section 7). Full responses are deliberately not stored, because they contain logins, avatars, e-mail-bearing texts and comment bodies.

## 1. `repositories_v2.csv` (one row per repository)

| Column | Type | Source / definition |
|---|---|---|
| repository_id | int | `repo.id` (stable across renames; primary key) |
| full_name | str | `repo.full_name` at collection time (after redirects) |
| requested_name | str | name in `config/repositories_v2.csv` |
| owner_name, owner_type | str | `repo.owner.login`, `repo.owner.type` (Organization/User). Project namespace, not a person-level field. |
| language | str | `repo.language` (GitHub linguist, primary language) at collection time |
| languages_bytes_json | json | `GET /repos/{r}/languages` (bytes per language) |
| stargazers_count, forks_count | int | repo metadata at collection time |
| has_issues, archived, fork | bool | repo metadata |
| license_spdx | str | `repo.license.spdx_id` |
| created_at, pushed_at | ts | repo metadata |
| redirected | bool | the requested name redirected (repository renamed or transferred) |
| collected_at | ts | when the metadata were retrieved |
| group | A/B | A = original seven repositories, B = new sample (config) |
| stratum | str | language stratum from the config (Python, JavaScript/TypeScript, Java, C++, Go, Rust) |
| original_name | str | name used in the v1 data, if different (`facebook/react`) |
| frame_status | str | `complete` when all slices were enumerated |
| frame_size | int | issues in the cohort frame (after dropping PRs, duplicates, out-of-window items) |
| search_total_count_sum | int | sum of Search `total_count` over the final slices |
| search_items_returned | int | items actually returned by Search (before dropping) |
| search_slices, search_slices_split | int | number of final slices; slices split because they exceeded 1 000 results |
| search_incomplete_results | bool | any slice returned `incomplete_results = true` |
| frame_duplicates_dropped, frame_prs_dropped, frame_outside_window_dropped | int | items removed while building the frame (documented in `frames/<repo>.meta.json`) |
| frame_built_at | ts | end of frame enumeration |
| sample_size | int | `min(200, frame_size)` |
| sample_seed_string | str | `"<random_seed>:<repository_id>"` |
| sample_frame_sha256 | str | SHA-256 of the frame file the sample was drawn from |

## 2. `issue_frame_v2.csv` (sampling frame, one row per cohort issue)

| Column | Type | Definition |
|---|---|---|
| repository_id, full_name, number | | issue key |
| created_at | ts | `created_at` from the Search item |
| state_at_frame | open/closed | state when the frame was built (may differ from the later issue object) |
| in_sample | 0/1 | issue was drawn into the sample |

## 3. `issues_v2.csv` (one row per sampled issue)

Key: (`repository_id`, `number`). Rows exist for **every** sampled issue, including unavailable ones.

| Column | Type | Source / definition |
|---|---|---|
| repository_id, full_name, group, stratum, number | | key and repository context |
| issue_fetch_status | int | 200 when an issue record exists (Search item or, in the pilot, detail endpoint); 404/410 only for pilot detail records |
| issue_source | str | `search` (A-P1) or `detail` (pilot) |
| transferred | bool | `repository_url` of the issue differs from the repository |
| issue_collected_at | ts | when the issue object was retrieved |
| timeline_status | int | HTTP status of the timeline request; empty = not attempted |
| timeline_pages | int | number of timeline pages downloaded (per_page = 100) |
| timeline_n_events | int | number of timeline entries stored |
| timeline_collected_at | ts | when the last timeline page was retrieved |
| issue_id | int | `issue.id` |
| title | str | `issue.title` (needed for the title-prefix classification rule; not intended for publication) |
| title_emails_masked | int | number of e-mail-like strings replaced by `<email>` in the title (collector rule since 2026-11-13; one title in the full collection was masked afterwards with `redact_logins_v2.py`). Empty for pilot records collected before the rule. |
| state | open/closed | `issue.state` at collection time |
| state_reason | str | `issue.state_reason`: completed / not_planned / duplicate / reopened / empty (null) |
| created_at, updated_at, closed_at | ts | issue timestamps; `closed_at` empty for open issues (**never imputed**) |
| comments | int | `issue.comments` |
| locked, active_lock_reason | | lock state |
| author_association | str | association of the reporter with the repository (OWNER, MEMBER, COLLABORATOR, CONTRIBUTOR, NONE, …) |
| assignees_count | int | number of current assignees (identities not stored) |
| milestone_title | str | current milestone |
| type_key_present | bool | the `type` key exists in the API response (owner type dependent) |
| type_name | str | native GitHub issue type (`issue.type.name`), empty if none |
| is_pull_request | bool | `pull_request` key present (must be False) |
| body_present, body_length | bool, int | whether the issue has a body and its length; **the body itself is not stored** |
| reactions_total | int | `issue.reactions.total_count` |
| sub_issues_total | int | `issue.sub_issues_summary.total`, if provided |
| html_url | str | link to the issue |
| author_id_hash, author_type, author_bot_login | | reporter, pseudonymised (section 7) |
| closed_by_id_hash, closed_by_type, closed_by_bot_login | | account that closed the issue, pseudonymised. **Derived from the timeline** (A-P1): actor of the last `closed` entry (pilot: identical to the API `closed_by` in 340/340). **Null** for open issues and for closed issues without a `closed` entry. Never invented. |
| closed_by_source | str | `timeline_last_closed_event` or empty |
| closed_by_api_id_hash | str | `closed_by` from the API issue object, only in pilot detail records; used only for the check I21 |
| labels_count | int | number of current labels (names in `issue_labels_v2.csv`) |
| n_closed_events, n_reopened_events | int | `closed` / `reopened` entries in the timeline |
| last_closed_event_at | ts | latest `closed` entry in the timeline |
| is_open | 0/1 | `state == open` |
| lifetime_hours | float | **primary metric (A-P3):** closed issues only, `closed_at` − `created_at`. **Empty for open issues** (right-censored, see `censored_at`). |
| lifetime_v1_hours | float | **control variant (v1 rule):** closed issues only, (last `closed` event, else `closed_at`) − `created_at`. Pilot finding F1: a change of the close reason adds a `closed` event without moving `closed_at`, so this rule can overstate lifetime. |
| lifetime_v1_source | str | `last_closed_event` or `closed_at` (no `closed` entry in the timeline); empty for open issues |
| n_closed_events_after_closed_at | int | `closed` events more than 5 s after `closed_at` (close-reason changes, duplicate bot closes) |
| censored_at | ts | open issues only: collection time = censoring time |
| observed_hours | float | collection time − `created_at` |
| closed_at_vs_last_close_s | int | last closed event − `closed_at` in seconds (anomaly indicator) |
| state_at_24h, state_at_48h | open/closed | state at `created_at + L` (section 5) |
| state_at_24h_rule, state_at_48h_rule | str | `timeline`, `closed_at_fallback`, `no_timeline`, `not_observed_yet` |

## 4. `issue_labels_v2.csv` (issue × current label)

`repository_id`, `full_name`, `number`, `label`. One row per label currently on the issue. Labels are stored as separate rows, so label names that contain commas stay intact. That was a risk in v1, where labels were joined with ", ". Label *history* is in `events_v2.csv` (`labeled` / `unlabeled`).

## 5. `events_v2.csv` (one row per timeline entry)

| Column | Type | Definition |
|---|---|---|
| repository_id, full_name, number | | issue key |
| seq | int | 1-based position in the API response (preserves API order for ties) |
| event | str | raw GitHub event name (`commented`, `labeled`, `closed`, `cross-referenced`, …), not normalised |
| event_id | int | `id` of the entry, if provided (`cross-referenced` and `committed` have none) |
| timestamp | ts | `created_at`, else `submitted_at`, else `committer.date` |
| timestamp_source | str | which field `timestamp` comes from, or `none` |
| hours_since_creation | float | `timestamp − issue.created_at` in hours |
| actor_id_hash, actor_type, actor_bot_login | | account that performed the event (`actor`, or `user` for comments), pseudonymised |
| author_association | str | for `commented` entries |
| label_name | str | `labeled` / `unlabeled` |
| state_reason | str | `closed` / `reopened` entries. **Pilot finding F2:** in the timeline it is filled only for `not_planned` and `duplicate`; closures as completed have null (fmt 212/212). Use the issue-level `state_reason` as the authoritative reason. |
| commit_id | str | `closed` / `referenced`: commit that closed or referenced the issue |
| lock_reason | str | `locked` |
| issue_type_name, prev_issue_type_name | str | `issue_type_added` / `_changed` / `_removed` |
| milestone_title | str | `milestoned` / `demilestoned` |
| source_type, source_number, source_repository_url, source_is_pull_request | | `cross-referenced`: referencing issue or PR (no text) |
| performed_via_app | str | slug of the GitHub App that performed the action (bot detection) |
| body_length | int | `commented`: length of the comment; **the text is not stored** |
| renamed | bool | `renamed` entry (old and new titles are not stored) |
| updated_at | ts | `commented`: last edit time |

Events are stored **as received, including events after closure**. Rules such as "exclude events after the final closure" or "landmark windows" are applied in the analysis, not in the data.

**`events_v2.csv` contains no `cross-referenced` entries**: the fine-grained token of the first pass did not return them. They are in `crossrefs_v2.csv` (section 5a).

## 5a. `crossrefs_v2.csv` (second collection pass, 2026-11-26)

Built by `src/build_crossrefs_v2.py` from `data/raw/full/crossrefs/*.jsonl` (collected by `src/collect_crossrefs_v2.py` with a classic token). One row per `cross-referenced` entry **created before the first-pass collection of the issue** (`issues_v2.timeline_collected_at`); 7 245 rows, 64 later entries dropped. Columns are a subset of `events_v2.csv`: `repository_id`, `full_name`, `number`, `seq` (1 000 000 + position among the cross-references, so that they follow other events with the same timestamp), `event`, `event_id` (empty), `timestamp`, `timestamp_source`, `hours_since_creation`, `actor_id_hash`, `actor_type`, `actor_bot_login` (pseudonymised with the same key as the first pass), `source_type`, `source_number`, `source_repository_url`, `source_is_pull_request`, and `collection_pass` = 2. The analysis (`common.load`) appends these rows to `events_v2.csv`; first-pass rows get `collection_pass` = 1.

## 6. `collection_runs_v2.csv`

`run_id`, `script`, `dataset`, `started_at`, `finished_at`, `python`, `platform`, `requests_version`, `pseudonym_key_fingerprint` (first 12 hex characters of SHA-256 of the key; it checks that runs used the same key without revealing it), `requests`, `retries`, `network_errors`, `rate_limit_waits`, `rate_limit_wait_seconds`, `http_errors_json`, `repositories`.

## 7. Personal data: what is and is not stored

| Data | Stored? | Justification |
|---|---|---|
| GitHub login of people | **no** | not needed. Accounts are represented by `*_id_hash` = first 16 hex characters of HMAC-SHA256(secret key, `"user:" + account id`). The key is outside the project (`~/.ilc2/pseudonym_key.txt`) and must never be published. Hashes are stable across runs with the same key, so "same person" analyses (for example the first comment by someone other than the author) remain possible. |
| Login of bots | yes (`*_bot_login`) | only for accounts of type `Bot`, logins on `known_bot_logins` in the config, or logins matching `bot_login_patterns` (since A-P2 only `[bot]$`; the pattern `bot$` was removed). Needed for bot filtering in the 24 h / 48 h analysis. **Limitation:** a human whose login ends with "bot" would be stored. **This happened in the pilot:** 3 uncertain logins in fmtlib/fmt. They were removed with `redact_logins_v2.py` (decision A-P2; hash and type kept). With the pattern removed, account bots of type `User` are identified only through the reviewed `known_bot_logins`. Validation check P04 verifies that every stored login is allowed by the current rules. |
| E-mail addresses | no | never requested. Bodies that may contain them are dropped. **Issue titles can contain e-mail addresses** (1 case in the full collection): they are masked as `<email>` by the collector (`mask_emails`) and in stored data by `redact_logins_v2.py`. Validation check P05 must be 0. |
| Issue body | **no** (only presence and length) | **Author decision 2026-11-12:** bodies are not stored. If text classification (CLASSIFICATION_PLAN H5) is done later, the text should be processed **transiently**: fetched, turned into derived features in memory (for example template headings or a model's type prediction), and discarded, without permanent storage. |
| Comment bodies | no (only length) | not needed |
| Rename titles, commit messages | no | not needed |
| Issue title | yes | needed for the title-prefix rule (H4), as in v1. Publish only issue numbers/URLs. |
| Request log | URL, query, status, rate-limit headers, timing | no credentials. The `Authorization` header is never logged. A redaction step replaces the token if it ever appeared in a log line. |
