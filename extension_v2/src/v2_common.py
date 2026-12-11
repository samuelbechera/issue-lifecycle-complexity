"""
Shared infrastructure for the extension_v2 collector.

Responsibilities (nothing project-specific beyond this):
  * paths and the write guard (outputs only under extension_v2/),
  * integrity check of the original project files,
  * GitHub HTTP client: token from the environment only, pacing,
    primary/secondary rate limits, retry with exponential backoff,
    pagination via the Link header, request log without secrets,
  * pseudonymisation of GitHub accounts (HMAC-SHA256),
  * minimisation of API objects to whitelisted, non-content fields,
  * crash-safe JSON Lines storage used for resuming.

The GitHub token is read from the environment variable GITHUB_TOKEN and is
never written to disk, logs or exceptions.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import platform
import random
import re
import secrets
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator

import requests

# --------------------------------------------------------------------------
# Paths and guards
# --------------------------------------------------------------------------

EXT_ROOT = Path(__file__).resolve().parent.parent          # extension_v2/
PROJECT_ROOT = EXT_ROOT.parent
CONFIG_DIR = EXT_ROOT / "config"
INVENTORY = EXT_ROOT / "docs" / "v1_dependencies.sha256"
DEFAULT_KEY_FILE = Path.home() / ".ilc2" / "pseudonym_key.txt"

TOKEN_ENV = "GITHUB_TOKEN"
KEY_FILE_ENV = "ILC2_PSEUDONYM_KEY_FILE"
DATA_ROOT_ENV = "ILC2_DATA_ROOT"          # used by the test-suite only

TOKEN_HELP = """
GITHUB_TOKEN is not set, so the collection was stopped. Nothing was downloaded.

How to set it safely (Windows PowerShell; only for the current terminal):
  1. github.com -> Settings -> Developer settings -> Personal access tokens
     -> Fine-grained tokens -> Generate new token
       * Repository access: "Public repositories (read-only)"
       * Permissions: none (public data needs no extra permission)
       * Expiration: 30 days
  2. In the terminal where you run the collector:
       $env:GITHUB_TOKEN = Read-Host -MaskInput "GitHub token"
     (Read-Host keeps the token out of the PowerShell history; on Windows
      PowerShell 5.1 use:  $s = Read-Host -AsSecureString;
      $env:GITHUB_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
      [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)) )
  3. Run the collector. Afterwards:  Remove-Item Env:GITHUB_TOKEN
Never put the token in a file inside the project, in a script or in a CSV.
See extension_v2/docs/COLLECTOR_USAGE.md.
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def data_root(dataset: str) -> Path:
    """Return extension_v2/data (or the test root) for a dataset name."""
    if not re.fullmatch(r"[a-z0-9_]+", dataset):
        raise ValueError("dataset name must be [a-z0-9_]+")
    base = Path(os.environ.get(DATA_ROOT_ENV, EXT_ROOT / "data")).resolve()
    return base


def raw_dir(dataset: str) -> Path:
    return guarded(data_root(dataset) / "raw" / dataset)


def processed_dir(dataset: str) -> Path:
    return guarded(data_root(dataset) / "processed" / dataset)


def guarded(path: Path) -> Path:
    """Refuse any output path outside extension_v2/ (or the test data root)."""
    path = path.resolve()
    allowed = [EXT_ROOT.resolve()]
    if os.environ.get(DATA_ROOT_ENV):
        allowed.append(Path(os.environ[DATA_ROOT_ENV]).resolve())
    if not any(path == a or a in path.parents for a in allowed):
        raise PermissionError(f"refusing to write outside extension_v2/: {path}")
    return path


def verify_originals() -> tuple[int, list[str]]:
    """Check SHA-256 (independent of line endings) of src/ and data/ of the first study. Returns (n, changed)."""
    changed, n = [], 0
    for line in INVENTORY.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        digest, rel = line.split(None, 1)
        rel = rel.lstrip("*").strip()
        n += 1
        p = PROJECT_ROOT / rel
        if not p.exists() or hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            changed.append(rel)
    return n, changed


def require_originals_unchanged() -> None:
    n, changed = verify_originals()
    if changed:
        sys.exit(f"ORIGINAL PROJECT FILES CHANGED ({len(changed)}): {changed[:5]} - stopping.")
    print(f"[guard] {n} original project files unchanged.")


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

CONFIG_FILE_ENV = "ILC2_CONFIG_FILE"      # test-suite only
REPOS_FILE_ENV = "ILC2_REPOS_FILE"        # test-suite only


def load_config() -> dict:
    path = Path(os.environ.get(CONFIG_FILE_ENV, CONFIG_DIR / "collection_config.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def load_repositories() -> list[dict]:
    import csv
    path = Path(os.environ.get(REPOS_FILE_ENV, CONFIG_DIR / "repositories_v2.csv"))
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def select_repositories(names: list[str] | None, pilot: bool, allow_pending: bool) -> list[dict]:
    repos = load_repositories()
    if pilot:
        chosen = [r for r in repos if r["in_pilot"] == "1"]
    elif names:
        index = {r["full_name"].lower(): r for r in repos}
        missing = [n for n in names if n.lower() not in index]
        if missing:
            sys.exit(f"Not in config/repositories_v2.csv: {missing}")
        chosen = [index[n.lower()] for n in names]
    else:
        chosen = repos
    blocked = [r["full_name"] for r in chosen if r["status"] != "approved"]
    if blocked and not allow_pending:
        sys.exit(f"Repositories without approval (status != approved): {blocked}. "
                 "Resolve the decision or pass --allow-pending.")
    return chosen


def slug(full_name: str) -> str:
    return full_name.replace("/", "__")


# --------------------------------------------------------------------------
# Pseudonymisation
# --------------------------------------------------------------------------

class Pseudonymizer:
    """HMAC-SHA256 of the numeric GitHub account id with a secret local key.

    The key lives outside the project (default ~/.ilc2/pseudonym_key.txt) and
    is created on first use. Without the key the hashes cannot be linked back
    to accounts; with the same key they are stable across runs.
    """

    def __init__(self, config: dict):
        key_file = Path(os.environ.get(KEY_FILE_ENV, DEFAULT_KEY_FILE))
        if not key_file.exists():
            key_file.parent.mkdir(parents=True, exist_ok=True)
            key_file.write_text(secrets.token_hex(32), encoding="utf-8")
            print(f"[pseudonym] created a new secret key at {key_file} (keep it private, outside the project)")
        self._key = key_file.read_text(encoding="utf-8").strip().encode()
        self.key_fingerprint = hashlib.sha256(self._key).hexdigest()[:12]
        self.known_bots = {b.lower() for b in config.get("known_bot_logins", [])}
        self.bot_patterns = [re.compile(p, re.IGNORECASE) for p in config.get("bot_login_patterns", [])]

    def account(self, obj: dict | None) -> dict | None:
        """Return {id_hash, type, bot_login} for a GitHub user object.

        bot_login is kept only for accounts of type Bot, logins on the
        configured list of known bots, or logins matching the bot patterns.
        Human logins are never stored.
        """
        if not obj:
            return None
        acc_id = obj.get("id")
        login = obj.get("login") or ""
        acc_type = obj.get("type")
        id_hash = None
        if acc_id is not None:
            id_hash = hmac.new(self._key, f"user:{acc_id}".encode(), hashlib.sha256).hexdigest()[:16]
        is_botlike = (acc_type == "Bot" or login.lower() in self.known_bots
                      or any(p.search(login) for p in self.bot_patterns))
        return {"id_hash": id_hash, "type": acc_type, "bot_login": login if is_botlike else None}


# --------------------------------------------------------------------------
# Minimisation of API objects (whitelists; no bodies, no logins, no e-mails)
# --------------------------------------------------------------------------

def minimize_repository(repo: dict, languages: dict | None) -> dict:
    owner = repo.get("owner") or {}
    lic = repo.get("license") or {}
    return {
        "repository_id": repo.get("id"),
        "full_name": repo.get("full_name"),
        "owner_name": owner.get("login"),       # public project namespace, not a person-level field
        "owner_type": owner.get("type"),
        "language": repo.get("language"),
        "languages_bytes": languages,
        "stargazers_count": repo.get("stargazers_count"),
        "forks_count": repo.get("forks_count"),
        "open_issues_and_prs_count": repo.get("open_issues_count"),
        "has_issues": repo.get("has_issues"),
        "has_discussions": repo.get("has_discussions"),
        "archived": repo.get("archived"),
        "fork": repo.get("fork"),
        "disabled": repo.get("disabled"),
        "visibility": repo.get("visibility"),
        "license_spdx": lic.get("spdx_id"),
        "default_branch": repo.get("default_branch"),
        "created_at": repo.get("created_at"),
        "pushed_at": repo.get("pushed_at"),
        "updated_at": repo.get("updated_at"),
        "topics": repo.get("topics"),
    }


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_MASK = "<email>"


def mask_emails(text):
    """Replace e-mail-like strings (found in a real issue title in the full collection)."""
    if not isinstance(text, str):
        return text, 0
    masked, n = EMAIL_RE.subn(EMAIL_MASK, text)
    return masked, n


def minimize_issue(issue: dict, pz: Pseudonymizer) -> dict:
    body = issue.get("body")
    title, n_masked = mask_emails(issue.get("title"))
    itype = issue.get("type")
    milestone = issue.get("milestone") or {}
    reactions = issue.get("reactions") or {}
    sub = issue.get("sub_issues_summary") or {}
    return {
        "issue_id": issue.get("id"),
        "number": issue.get("number"),
        "title": title,
        "title_emails_masked": n_masked,
        "state": issue.get("state"),
        "state_reason": issue.get("state_reason"),
        "created_at": issue.get("created_at"),
        "updated_at": issue.get("updated_at"),
        "closed_at": issue.get("closed_at"),
        "comments": issue.get("comments"),
        "locked": issue.get("locked"),
        "active_lock_reason": issue.get("active_lock_reason"),
        "author_association": issue.get("author_association"),
        "author": pz.account(issue.get("user")),
        "closed_by": pz.account(issue.get("closed_by")),
        "labels": [l.get("name") if isinstance(l, dict) else l for l in issue.get("labels") or []],
        "assignees_count": len(issue.get("assignees") or []),
        "milestone_title": milestone.get("title"),
        "type_key_present": "type" in issue,
        "type_name": itype.get("name") if isinstance(itype, dict) else None,
        "type_id": itype.get("id") if isinstance(itype, dict) else None,
        "is_pull_request": "pull_request" in issue,
        "repository_url": issue.get("repository_url"),
        "html_url": issue.get("html_url"),
        "body_present": bool(body),
        "body_length": len(body) if body else 0,
        "reactions_total": reactions.get("total_count"),
        "sub_issues_total": sub.get("total"),
        "performed_via_app": (issue.get("performed_via_github_app") or {}).get("slug"),
        "api_keys": sorted(issue.keys()),
    }


ACCOUNT_FIELDS = ("actor", "user", "assignee", "assigner", "requested_reviewer")


def minimize_event(ev: dict, pz: Pseudonymizer) -> dict:
    """Whitelisted fields of one timeline entry. Content (bodies, rename
    titles, commit messages) is dropped; accounts are pseudonymised."""
    out: dict = {"event": ev.get("event"), "id": ev.get("id")}
    for key in ("created_at", "updated_at", "submitted_at", "state_reason", "commit_id",
                "lock_reason", "author_association", "state"):
        if key in ev:
            out[key] = ev.get(key)
    # actor: timeline comments carry `user` (and sometimes `actor`)
    actor = ev.get("actor") or ev.get("user")
    out["actor"] = pz.account(actor)
    for key in ("assignee", "assigner", "requested_reviewer"):
        if ev.get(key):
            out[key] = pz.account(ev.get(key))
    if isinstance(ev.get("label"), dict):
        out["label_name"] = ev["label"].get("name")
    if isinstance(ev.get("milestone"), dict):
        out["milestone_title"] = ev["milestone"].get("title")
    if isinstance(ev.get("issue_type"), dict):
        out["issue_type_name"] = ev["issue_type"].get("name")
    if isinstance(ev.get("prev_issue_type"), dict):
        out["prev_issue_type_name"] = ev["prev_issue_type"].get("name")
    if "rename" in ev:
        out["renamed"] = True
    if isinstance(ev.get("source"), dict):
        src = ev["source"].get("issue") or {}
        out["source_type"] = ev["source"].get("type")
        out["source_number"] = src.get("number")
        out["source_repository_url"] = src.get("repository_url")
        out["source_is_pull_request"] = "pull_request" in src
    for key in ("sub_issue", "parent_issue", "blocking_issue", "blocked_issue"):
        if isinstance(ev.get(key), dict):
            out[f"{key}_number"] = ev[key].get("number")
            out[f"{key}_repository_url"] = ev[key].get("repository_url")
    if ev.get("event") == "committed":
        # committed entries have no created_at; keep the committer date separately
        out["committer_date"] = ((ev.get("committer") or {}).get("date"))
        out["sha"] = ev.get("sha")
    app = ev.get("performed_via_github_app")
    if isinstance(app, dict):
        out["performed_via_app"] = app.get("slug")
    if ev.get("event") == "commented":
        out["body_length"] = len(ev.get("body") or "")
    out["api_keys"] = sorted(ev.keys())
    return out


# --------------------------------------------------------------------------
# JSON Lines with crash-safe resume
# --------------------------------------------------------------------------

def jsonl_read(path: Path) -> list[dict]:
    """Read records; a trailing incomplete line (crash during write) is cut off
    from the file and reported, so the next append starts on a clean line."""
    if not path.exists():
        return []
    raw = path.read_bytes()
    records, good_end = [], 0
    pos = 0
    for line in raw.splitlines(keepends=True):
        stripped = line.strip()
        complete = line.endswith(b"\n")
        if stripped:
            try:
                records.append(json.loads(stripped))
            except json.JSONDecodeError:
                if complete:
                    raise RuntimeError(f"corrupt line in the middle of {path} at byte {pos}")
                break
        pos += len(line)
        if complete:
            good_end = pos
    if good_end < len(raw):
        print(f"[resume] {path.name}: removed an incomplete trailing record ({len(raw) - good_end} bytes)")
        with path.open("r+b") as f:
            f.truncate(good_end)
    return records


def jsonl_append(path: Path, record: dict) -> None:
    guarded(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def json_write(path: Path, obj) -> None:
    guarded(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


# --------------------------------------------------------------------------
# HTTP client
# --------------------------------------------------------------------------

class TokenMissing(SystemExit):
    pass


class RequestFailed(Exception):
    def __init__(self, status, url, detail):
        super().__init__(f"HTTP {status} for {url}: {detail}")
        self.status = status


@dataclass
class GitHubClient:
    config: dict
    run_id: str
    log_path: Path
    api_base: str | None = None
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.time
    _last_call: dict = field(default_factory=dict)
    stats: dict = field(default_factory=lambda: {"requests": 0, "retries": 0, "rate_limit_waits": 0,
                                                  "rate_limit_wait_seconds": 0.0, "network_errors": 0,
                                                  "http_errors": {}})

    def __post_init__(self):
        token = os.environ.get(TOKEN_ENV, "").strip()
        if not token:
            print(TOKEN_HELP, file=sys.stderr)
            raise TokenMissing(2)
        self._token = token
        self.api_base = (self.api_base or self.config["api_base"]).rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": self.config["api_version"],
            "User-Agent": "msr-research-collector-v2",
            "Authorization": f"Bearer {token}",
        })
        self.session.max_redirects = 5

    # -- logging ----------------------------------------------------------
    def _log(self, entry: dict) -> None:
        text = json.dumps(entry, ensure_ascii=False, sort_keys=True)
        if self._token in text:                 # defensive: never persist the token
            text = text.replace(self._token, "***REDACTED***")
        guarded(self.log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")

    # -- pacing and limits --------------------------------------------------
    def _pace(self, resource: str) -> None:
        interval = self.config["min_interval_seconds"].get(resource, 0.75)
        last = self._last_call.get(resource)
        if last is not None:
            wait = interval - (self.clock() - last)
            if wait > 0:
                self.sleep(wait)
        self._last_call[resource] = self.clock()

    def _wait(self, seconds: float, reason: str) -> None:
        seconds = max(0.0, float(seconds))
        self.stats["rate_limit_waits"] += 1
        self.stats["rate_limit_wait_seconds"] += seconds
        print(f"  [wait] {reason}: {seconds:.0f}s", flush=True)
        self.sleep(seconds)

    def _backoff(self, attempt: int) -> float:
        base = self.config["backoff_base_seconds"] * (2 ** (attempt - 1))
        return min(self.config["backoff_cap_seconds"], base) * (0.5 + random.random() / 2)

    # -- main request ---------------------------------------------------------
    def get(self, path_or_url: str, params: dict | None = None, resource: str = "core",
            allow_status: tuple[int, ...] = ()) -> tuple[int, object, requests.Response | None]:
        """GET with pacing, rate-limit handling and retries.

        Returns (status, json_body_or_None, response). Statuses in allow_status
        (for example 404, 410, 422) are returned instead of raised.
        """
        url = path_or_url if path_or_url.startswith("http") else f"{self.api_base}{path_or_url}"
        max_attempts = self.config["max_attempts"]
        for attempt in range(1, max_attempts + 1):
            self._pace(resource)
            started = utc_now()
            t0 = self.clock()
            entry = {"run_id": self.run_id, "time": started, "url": url, "params": params,
                     "resource": resource, "attempt": attempt}
            try:
                resp = self.session.get(url, params=params, timeout=self.config["request_timeout_seconds"])
            except requests.RequestException as error:
                self.stats["network_errors"] += 1
                wait = self._backoff(attempt)
                entry.update({"status": None, "error": type(error).__name__, "sleep": round(wait, 2)})
                self._log(entry)
                if attempt == max_attempts:
                    raise RequestFailed(None, url, type(error).__name__)
                self.stats["retries"] += 1
                print(f"  [retry] network error {type(error).__name__}; backoff {wait:.0f}s", flush=True)
                self.sleep(wait)
                continue

            self.stats["requests"] += 1
            h = resp.headers
            entry.update({
                "status": resp.status_code,
                "duration_ms": round((self.clock() - t0) * 1000),
                "final_url": resp.url if resp.url != url else None,
                "redirected": bool(resp.history),
                "ratelimit_resource": h.get("x-ratelimit-resource"),
                "ratelimit_limit": h.get("x-ratelimit-limit"),
                "ratelimit_remaining": h.get("x-ratelimit-remaining"),
                "ratelimit_reset": h.get("x-ratelimit-reset"),
                "retry_after": h.get("retry-after"),
                "github_request_id": h.get("x-github-request-id"),
            })
            status = resp.status_code

            if status == 200:
                self._log(entry)
                self._respect_remaining(h)
                return status, resp.json(), resp

            if status in (403, 429) and self._is_rate_limited(resp):
                wait = self._rate_limit_wait(h, attempt)
                entry["sleep"] = round(wait, 2)
                self._log(entry)
                self._wait(wait, f"rate limit ({status}, resource={h.get('x-ratelimit-resource')})")
                continue

            if status >= 500:
                wait = self._backoff(attempt)
                entry["sleep"] = round(wait, 2)
                self._log(entry)
                self.stats["retries"] += 1
                self.sleep(wait)
                continue

            self._log(entry)
            self.stats["http_errors"][str(status)] = self.stats["http_errors"].get(str(status), 0) + 1
            if status in allow_status:
                try:
                    body = resp.json()
                except ValueError:
                    body = None
                return status, body, resp
            detail = resp.text[:200].replace(self._token, "***")
            raise RequestFailed(status, url, detail)
        raise RequestFailed(None, url, f"gave up after {max_attempts} attempts")

    @staticmethod
    def _is_rate_limited(resp) -> bool:
        h = resp.headers
        if h.get("retry-after") or h.get("x-ratelimit-remaining") == "0":
            return True
        text = resp.text.lower()
        return "rate limit" in text or "abuse" in text

    def _rate_limit_wait(self, h, attempt: int) -> float:
        # GitHub guidance: retry-after first; then x-ratelimit-reset when
        # remaining == 0; otherwise at least one minute, growing exponentially.
        if h.get("retry-after"):
            return float(h["retry-after"]) + 1
        if h.get("x-ratelimit-remaining") == "0" and h.get("x-ratelimit-reset"):
            return max(float(h["x-ratelimit-reset"]) - self.clock() + 3, 1)
        return min(60.0 * (2 ** (attempt - 1)), self.config["backoff_cap_seconds"])

    def _respect_remaining(self, h) -> None:
        remaining, reset = h.get("x-ratelimit-remaining"), h.get("x-ratelimit-reset")
        if remaining is None or reset is None:
            return
        if int(remaining) <= self.config["rate_limit_safety_margin"]:
            self._wait(max(float(reset) - self.clock() + 3, 0),
                       f"only {remaining} requests left for {h.get('x-ratelimit-resource')}")

    def paginate(self, path: str, params: dict, resource: str = "core",
                 items_key: str | None = None) -> Iterator[tuple[int, object, requests.Response]]:
        """Yield (page_number, page_body, response) following Link rel=next."""
        url, page_params, page = path, dict(params), 1
        while url:
            status, body, resp = self.get(url, page_params, resource=resource)
            yield page, body, resp
            next_url = resp.links.get("next", {}).get("url") if resp is not None else None
            url, page_params, page = next_url, None, page + 1


# --------------------------------------------------------------------------
# Run manifest
# --------------------------------------------------------------------------

def new_run(script: str, dataset: str, args: dict) -> dict:
    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:6],
        "script": script,
        "dataset": dataset,
        "args": args,
        "started_at": utc_now(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "requests_version": requests.__version__,
        "config": load_config(),
    }
