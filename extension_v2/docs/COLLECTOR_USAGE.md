# Collector usage (extension_v2)

All commands run from the project root in **PowerShell**. They use the existing environment `.venv` (Python 3.13.7, requests 2.34.2, pandas 3.1.0). No new packages are needed.

## 1. What the pipeline does

| Step | Script | Network | Writes |
|---|---|---|---|
| 1 | `extension_v2/src/collect_issues_v2.py` | yes (Search + 2 requests per repository) | `data/raw/<dataset>/{repositories,frames,samples,issues,runs,request_log}`. Issue records come from the Search items, so no per-issue request is sent (A-P1). |
| 2 | `extension_v2/src/collect_events_v2.py` | yes (1 request per timeline page) | `data/raw/<dataset>/{timelines,runs,request_log}` |
| (maintenance) | `extension_v2/src/redact_logins_v2.py` | no | sets disallowed bot logins to null and masks e-mail-like strings in issue titles in raw data; dry run by default, `--apply` to write; timestamped log in `results/redaction/<dataset>/` (never overwritten) |
| (reporting) | `extension_v2/src/summarize_collection_v2.py` | no | descriptive per-repository table and totals in `results/summary/<dataset>/` |
| (pilot only) | `extension_v2/src/compare_search_vs_detail_v2.py` | yes | evaluation of A-P1 |
| 3 | `extension_v2/src/build_processed_v2.py` | no | `data/processed/<dataset>/*.csv` |
| 4 | `extension_v2/src/validate_dataset_v2.py` | no | `results/validation/<dataset>/` |
| test | `extension_v2/tests/test_collector_mock.py` | no (local mock API) | temporary folder, deleted afterwards |

Every script:
- writes **only** under `extension_v2/` (enforced by a path guard),
- checks the SHA-256 of the 87 original project files at start and at end, and stops if any changed,
- never writes the token anywhere.

Configuration: `extension_v2/config/collection_config.json` (cohort, seed, sample size, pacing) and `extension_v2/config/repositories_v2.csv` (31 repositories, group, stratum, approval status, pilot flag). Selection rules: `docs/selection_criteria_v2.md`.

## 2. GitHub token (required)

The collectors refuse to run without `GITHUB_TOKEN` and exit with code 2 before sending any request.

1. github.com → *Settings* → *Developer settings* → *Personal access tokens* → **Fine-grained tokens** → *Generate new token*
   - **Repository access: Public repositories (read-only)**
   - **Permissions: none.** Reading public issues needs no extra permission.
   - **Expiration: 30 days**
2. Set it **only in the current terminal**, without echoing it and without saving it in the history (Windows PowerShell 5.1):
   ```powershell
   $s = Read-Host "GitHub token" -AsSecureString
   $env:GITHUB_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
   Remove-Variable s
   ```
   PowerShell 7 can use `Read-Host -MaskInput`.
3. After the collection: `Remove-Item Env:GITHUB_TOKEN`. Revoke the token when the project no longer needs it.

Never put the token in a file in the project (`.env`, scripts, notebooks, CSV) or pass it as a command-line argument.

If Claude Code runs the collection, the token must be present in the environment of the VS Code process. Set it as a user environment variable (`[Environment]::SetEnvironmentVariable('GITHUB_TOKEN', $env:GITHUB_TOKEN, 'User')`), restart VS Code, and remove it afterwards with `[Environment]::SetEnvironmentVariable('GITHUB_TOKEN', $null, 'User')`. **This is less safe than the session variable**, because the token stays in the user profile until it is removed.

### Fine-grained tokens omit cross-references (found 2026-11-26)

A fine-grained token with "Public repositories (read-only)" returns timelines **without `cross-referenced` events**,
although the same endpoint returns them without a token or with a classic token. This is why the first collection
pass has no cross-references. `src/collect_crossrefs_v2.py --test` checks a token on 5 issues; with the fine-grained
token it returned 0 of 34 cross-references, with a classic token without scopes 34 of 34. Use a **classic token
without any scopes** for timelines.

The second pass that adds the cross-references:

```powershell
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\collect_crossrefs_v2.py --test
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\collect_crossrefs_v2.py --approved-full-collection
.\.venv\Scripts\python.exe -X utf8 extension_v2\srcuild_crossrefs_v2.py
```

## 3. Pseudonymisation key

On the first run the collector creates a random secret key in `%USERPROFILE%\.ilc2\pseudonym_key.txt`, **outside the project**. Back it up privately. With the same key, account hashes stay the same across runs (pilot, full collection, re-runs). With a new key they change. **Never publish or commit the key.** The run manifest stores only a 12-character fingerprint of it.

## 4. Pilot (fmtlib/fmt, rust-lang/rust)

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\collect_issues_v2.py --pilot
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\collect_events_v2.py --pilot
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\build_processed_v2.py --dataset pilot
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\validate_dataset_v2.py --dataset pilot
```

Measured in the pilot (with detail requests, before A-P1): 70 search and 806 core requests, 13 min 53 s. Without detail requests about 400 fewer core requests. Outputs go to `data/raw/pilot/`, `data/processed/pilot/` and `results/validation/pilot/`.

## 5. Full collection (only after the author approves it)

Non-pilot runs require the explicit flag `--approved-full-collection`. Repositories whose status is not `approved` are refused unless `--allow-pending` is given. Since 2026-11-12 all 31 repositories are approved (conflict C1 resolved: R-ORG applies to group B only).

Done before the full collection (2026-11-12): `rust-rfcbot` added to `known_bot_logins`, the pattern `bot$` removed (A-P2), detail requests removed (A-P1), search interval 3.0 s (A-P4).

```powershell
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\collect_issues_v2.py --all --approved-full-collection
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\collect_events_v2.py --all --approved-full-collection
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\build_processed_v2.py --dataset full
.\.venv\Scripts\python.exe -X utf8 extension_v2\src\validate_dataset_v2.py --dataset full
```

`--repos owner/name ...` runs a subset. Estimate for all 31 repositories after A-P1: ≈ 720 search and ≈ 5 800 core requests, **≈ 2 hours**. That is below the primary limit of 5 000 core requests/hour at the configured pacing of ≥ 0.75 s per request. Actual figures: `FULL_COLLECTION_RESULTS.md`.

## 6. Interruptions and resuming

Simply run the same command again.
- Repository metadata, completed frames and drawn samples are reused.
- Issues and timelines already stored are skipped. Records are appended one by one with `fsync`. A record cut off by a crash is detected, removed and fetched again (the message `[resume] … removed an incomplete trailing record`).
- A failed timeline (after all retries) is not stored, so it is retried on the next run.
- **The sample never changes silently.** If a frame is rebuilt (`--refresh-frame`) and differs, the script stops. Only `--resample` (after review) draws a new sample.

## 7. Rate limits and errors

| Situation | Behaviour |
|---|---|
| pacing | ≥ 0.75 s between core requests, ≥ 3.0 s between search requests (A-P4: the pilot hit one secondary limit at 2.2 s) |
| `x-ratelimit-remaining` ≤ 5 | waits until `x-ratelimit-reset` + 3 s |
| 403/429 with `retry-after` | waits `retry-after` + 1 s |
| 403/429 with `x-ratelimit-remaining: 0` | waits until `x-ratelimit-reset` |
| other 403/429 rate limit | ≥ 60 s, doubling per attempt (cap 300 s) |
| 5xx, network error, timeout | exponential backoff with jitter (2, 4, 8 … s, cap 300 s), at most 8 attempts |
| 404/410 issue | kept in the sample, flagged (`issue_fetch_status`) |
| renamed repository | followed via redirect; the new `full_name` is used for search |
| Search slice > 1 000 results | slice split in halves until each part fits |

## 8. Per-issue detail request (removed, A-P1)

Until the pilot, `collect_issues_v2.py` downloaded `GET /repos/{r}/issues/{n}` for every sampled issue. The pilot showed that all 26 compared fields of the Search item equal the detail object (400/400). The only field missing from Search, `closed_by`, equals the actor of the last `closed` timeline entry in 340/340 cases. **Since 2026-11-12 the detail request is not sent.** Issue records are the minimised Search items (`source = search`), and `closed_by` is derived from the timeline in `build_processed_v2.py`, or left null when no `closed` entry exists. Check R01 verifies that no detail request appears in the request logs of a search-only dataset.

When a repository is resumed after an interruption, its cohort is enumerated again. The sample is kept only if the set of frame numbers is unchanged (SHA-256 of the numbers). Otherwise the script stops for that repository, records the failure and continues with the next one.

## 9. Tests (offline)

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s extension_v2\tests -v
```

The tests start a local mock of the GitHub API and check every behaviour above. They also check that no token, human login, e-mail address or body text appears in any output file. Set `ILC2_KEEP_TEST_OUTPUT=1` to keep the temporary output for inspection.
