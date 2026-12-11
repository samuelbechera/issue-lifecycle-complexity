"""
Offline test-suite for the v2 collector, run against a local mock of the
GitHub REST API (no network, no real token).

Covers: token handling, rename redirects, Search slicing (> limit split),
PR filtering, pagination via Link headers, primary (403 + reset) and
secondary (429 + retry-after) rate limits, 5xx retry, dropped connections,
deleted issues, deterministic random sampling, resume after interruption
(including a truncated trailing record), minimisation/pseudonymisation,
processed tables, landmark states and validation checks.

Run:  .venv\\Scripts\\python.exe -m unittest discover -s extension_v2\\tests -v
"""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

EXT = Path(__file__).resolve().parent.parent
SRC = EXT / "src"
PY = sys.executable
TOKEN = "ghp_TESTTOKENabcdefghijklmnopqrstuvwxyz0123"

UTC = timezone.utc
HUMAN_A = {"login": "alice-human", "id": 11, "type": "User"}
HUMAN_B = {"login": "bob-human", "id": 12, "type": "User"}
BOT = {"login": "github-actions[bot]", "id": 41898282, "type": "Bot"}
USERBOT = {"login": "rustbot", "id": 50, "type": "User"}       # on known_bot_logins
HUMANBOT = {"login": "carlbot", "id": 13, "type": "User"}      # human whose login ends with "bot"


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- fixtures --
def build_fixtures():
    repos = {
        "mockorg/proj": {"id": 999, "full_name": "mockorg/proj", "owner": {"login": "mockorg", "type": "Organization"},
                         "language": "Rust", "stargazers_count": 10, "has_issues": True, "archived": False, "fork": False},
        "small/lib": {"id": 1000, "full_name": "small/lib", "owner": {"login": "small", "type": "User"},
                      "language": "C++", "stargazers_count": 5, "has_issues": True, "archived": False, "fork": False},
    }
    issues = {"mockorg/proj": {}, "small/lib": {}}
    timelines = {"mockorg/proj": {}, "small/lib": {}}
    # mockorg/proj: 30 issues in 2024 (8 in March -> split with limit 5), 2 in 2023, 1 PR
    n = 1
    dates = [datetime(2024, m, d, 12, tzinfo=UTC) for m, d in
             [(1, 5), (1, 20), (2, 2), (2, 14), (2, 28)] + [(3, d) for d in (1, 3, 5, 9, 12, 15, 20, 30)]
             + [(m, 10) for m in range(4, 13)] + [(m, 25) for m in range(4, 12)]]
    for d in [datetime(2023, 12, 31, 23, 59, 59, tzinfo=UTC), datetime(2023, 6, 1, tzinfo=UTC)] + dates:
        closed = d + timedelta(hours=5)
        issues["mockorg/proj"][n] = mk_issue("mockorg/proj", n, d, "closed", closed, "completed", HUMAN_A, comments=1)
        timelines["mockorg/proj"][n] = [comment(d + timedelta(hours=1), HUMAN_B, 1000 + n),
                                        state_ev("closed", closed, HUMAN_B, "completed", 5000 + n)]
        n += 1
    pr = mk_issue("mockorg/proj", n, datetime(2024, 5, 5, tzinfo=UTC), "closed", datetime(2024, 5, 6, tzinfo=UTC),
                  "completed", HUMAN_A)
    pr["pull_request"] = {"url": "x"}
    issues["mockorg/proj"][n] = pr

    base = {"k": 1}
    t = lambda h: datetime(2024, base["k"], 1, tzinfo=UTC) + timedelta(hours=h)
    s = issues["small/lib"]
    # 1: closed 10 h, reopened 30 h, closed 60 h -> closed at 24 h, open at 48 h
    s[1] = mk_issue("small/lib", 1, t(0), "closed", t(60), "completed", HUMAN_A, comments=0)
    timelines["small/lib"][1] = [state_ev("closed", t(10), HUMAN_B, "completed", 1),
                                 state_ev("reopened", t(30), HUMAN_A, None, 2),
                                 state_ev("closed", t(60), USERBOT, "not_planned", 3)]
    # 2: open, labels, native type
    base["k"] = 2
    s[2] = mk_issue("small/lib", 2, t(0), "open", None, None, HUMAN_A, comments=1, labels=["bug", "needs, triage"], type_name="Bug")
    timelines["small/lib"][2] = [{"event": "labeled", "id": 21, "created_at": iso(t(0)), "actor": BOT,
                                  "label": {"name": "bug"}},
                                 {"event": "issue_type_added", "id": 22, "created_at": iso(t(1)), "actor": HUMAN_B,
                                  "issue_type": {"name": "Bug"}},
                                 comment(t(2), HUMANBOT, 23)]
    # 3: deleted after the frame was built -> 404 on the timeline
    base["k"] = 3
    s[3] = mk_issue("small/lib", 3, t(0), "closed", t(2), "completed", HUMAN_A)
    # 4: 250 timeline entries (3 pages), comments=5 but 4 commented, events after close
    base["k"] = 4
    s[4] = mk_issue("small/lib", 4, t(0), "closed", t(100), "completed", HUMAN_A, comments=5)
    tl = [comment(t(1 + i), HUMAN_B, 400 + i) for i in range(4)]
    tl += [{"event": "subscribed", "id": 1000 + i, "created_at": iso(t(5 + i * 0.1)), "actor": HUMAN_A} for i in range(244)]
    tl += [state_ev("closed", t(100), HUMAN_B, "completed", 4001),
           {"event": "locked", "id": 4002, "created_at": iso(t(200)), "actor": BOT, "lock_reason": "resolved"}]
    timelines["small/lib"][4] = tl
    # 5: closed but no closed event (fallback) at 20 h
    base["k"] = 5
    s[5] = mk_issue("small/lib", 5, t(0), "closed", t(20), "not_planned", HUMAN_A)
    timelines["small/lib"][5] = [{"event": "converted_to_discussion", "id": 51, "created_at": iso(t(20)), "actor": HUMAN_B}]
    # 6: closed_at 100 s before closed event; tied timestamps; cross-reference without id
    base["k"] = 6
    s[6] = mk_issue("small/lib", 6, t(0), "closed", t(3), "duplicate", HUMAN_A)
    s[6]["title"] = "access request for dana.person@example.org"        # e-mail in a title must be masked
    timelines["small/lib"][6] = [{"event": "labeled", "id": 61, "created_at": iso(t(1)), "actor": HUMAN_B, "label": {"name": "x"}},
                                 {"event": "assigned", "id": 62, "created_at": iso(t(1)), "actor": HUMAN_B, "assignee": HUMAN_B},
                                 {"event": "cross-referenced", "created_at": iso(t(2)), "actor": HUMAN_A,
                                  "source": {"type": "issue", "issue": {"number": 77, "repository_url": "https://api.github.com/repos/o/r",
                                                                       "user": HUMAN_A, "body": "secret body", "pull_request": {}}}},
                                 state_ev("closed", t(3) + timedelta(seconds=100), HUMAN_B, "duplicate", 63)]
    return repos, issues, timelines


def mk_issue(repo, n, created, state, closed, reason, user, comments=0, labels=(), type_name=None):
    return {"id": 10_000 + n, "number": n, "title": f"Issue {n}", "state": state, "state_reason": reason,
            "created_at": iso(created), "updated_at": iso((closed or created) + timedelta(hours=1)),
            "closed_at": iso(closed) if closed else None, "comments": comments, "locked": False,
            "author_association": "NONE", "user": user, "closed_by": HUMAN_B if closed else None,
            "labels": [{"name": x} for x in labels], "assignees": [], "milestone": None,
            "type": {"id": 1, "name": type_name} if type_name else None,
            "repository_url": f"https://api.github.com/repos/{repo}", "html_url": f"https://github.com/{repo}/issues/{n}",
            "body": "Some text with alice@example.com", "reactions": {"total_count": 0}}


def comment(ts, user, cid):
    return {"event": "commented", "id": cid, "created_at": iso(ts), "updated_at": iso(ts), "user": user, "actor": user,
            "author_association": "MEMBER", "body": "comment body with a@b.c"}


def state_ev(kind, ts, actor, reason, eid):
    return {"event": kind, "id": eid, "created_at": iso(ts), "actor": actor, "state_reason": reason, "commit_id": None}


# ------------------------------------------------------------- mock server --
class MockGitHub(BaseHTTPRequestHandler):
    repos = issues = timelines = None
    counts: dict = {}
    faults: dict = {}
    lock = threading.Lock()

    def log_message(self, *a):
        pass

    def _send(self, status, body, headers=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _count(self, key):
        with self.lock:
            self.counts[key] = self.counts.get(key, 0) + 1
            return self.counts[key]

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            return self._send(401, {"message": "Bad credentials"})
        path = u.path
        n_all = self._count("ALL")
        k = self._count(path)
        rl = {"x-ratelimit-remaining": "4000", "x-ratelimit-reset": str(int(time.time()) + 3600),
              "x-ratelimit-resource": "search" if path.startswith("/search") else "core"}
        fault = self.faults.get((path, k))
        if fault == "drop":
            self.close_connection = True
            self.wfile.flush()
            self.connection.shutdown(2)
            return
        if fault == "502":
            return self._send(502, {"message": "bad gateway"}, rl)
        if fault == "429":
            return self._send(429, {"message": "secondary rate limit"}, {**rl, "retry-after": "1"})
        if fault == "403":
            return self._send(403, {"message": "API rate limit exceeded"},
                              {**rl, "x-ratelimit-remaining": "0", "x-ratelimit-reset": str(int(time.time()) + 1)})
        if path == "/repos/oldorg/proj":
            self.send_response(301)
            self.send_header("Location", f"http://{self.headers['Host']}/repositories/999")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path == "/repositories/999":
            return self._send(200, self.repos["mockorg/proj"], rl)
        m = re.fullmatch(r"/repos/([^/]+/[^/]+)", path)
        if m and m.group(1) in self.repos:
            return self._send(200, self.repos[m.group(1)], rl)
        m = re.fullmatch(r"/repos/([^/]+/[^/]+)/languages", path)
        if m:
            return self._send(200, {"Rust": 100}, rl)
        if path == "/search/issues":
            return self._search(q, rl)
        m = re.fullmatch(r"/repos/([^/]+/[^/]+)/issues/(\d+)", path)
        if m:
            repo, num = m.group(1), int(m.group(2))
            if repo == "small/lib" and num == 3:
                return self._send(404, {"message": "Not Found"}, rl)
            return self._send(200, self.issues[repo][num], rl)
        m = re.fullmatch(r"/repos/([^/]+/[^/]+)/issues/(\d+)/timeline", path)
        if m:
            repo, num = m.group(1), int(m.group(2))
            if repo == "small/lib" and num == 3:
                return self._send(404, {"message": "Not Found"}, rl)
            evs = self.timelines[repo].get(num, [])
            per, page = int(q.get("per_page", 30)), int(q.get("page", 1))
            chunk = evs[(page - 1) * per: page * per]
            hdr = dict(rl)
            if page * per < len(evs):
                hdr["Link"] = f'<http://{self.headers["Host"]}{path}?per_page={per}&page={page + 1}>; rel="next"'
            return self._send(200, chunk, hdr)
        return self._send(404, {"message": f"unknown {path}"})

    def _search(self, q, rl):
        query = q["q"]
        repo = re.search(r"repo:(\S+)", query).group(1)
        if repo not in self.issues:
            return self._send(422, {"message": "Validation Failed"}, rl)
        a, b = re.search(r"created:(\S+)\.\.(\S+)", query).groups()
        a, b = datetime.fromisoformat(a), datetime.fromisoformat(b)
        items = sorted((it for it in self.issues[repo].values()
                        if a <= datetime.fromisoformat(it["created_at"].replace("Z", "+00:00")) <= b),
                       key=lambda it: it["created_at"])
        per, page = int(q.get("per_page", 30)), int(q.get("page", 1))
        # real Search items have no closed_by (verified in the pilot: 340/340 only in the detail object)
        chunk = [{k: v for k, v in it.items() if k != "closed_by"} for it in items[(page - 1) * per: page * per]]
        hdr = dict(rl)
        if page * per < len(items):
            from urllib.parse import urlencode
            nq = urlencode({**q, "page": page + 1})
            hdr["Link"] = f'<http://{self.headers["Host"]}/search/issues?{nq}>; rel="next"'
        return self._send(200, {"total_count": len(items), "incomplete_results": False, "items": chunk}, hdr)


# -------------------------------------------------------------------- tests --
class CollectorMockTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        repos, issues, timelines = build_fixtures()
        MockGitHub.repos, MockGitHub.issues, MockGitHub.timelines = repos, issues, timelines
        MockGitHub.counts = {}
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), MockGitHub)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.tmp = Path(tempfile.mkdtemp(prefix="ilc2_test_"))
        cfg = json.loads((EXT / "config" / "collection_config.json").read_text(encoding="utf-8"))
        cfg.update({"max_issues_per_repository": 10, "search_max_results_per_query": 5, "per_page": 100,
                    "min_interval_seconds": {"core": 0, "search": 0}, "backoff_base_seconds": 0.05,
                    "backoff_cap_seconds": 0.2, "max_attempts": 5})
        (cls.tmp / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        with (cls.tmp / "repos.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["full_name", "group", "stratum", "original_name", "status", "in_pilot", "note"])
            w.writerow(["oldorg/proj", "B", "Rust", "", "approved", "1", "renamed in mock"])
            w.writerow(["small/lib", "B", "C++", "", "approved", "1", ""])
            w.writerow(["pending/repo", "B", "Go", "", "pending_decision", "0", ""])
        cls.env = {**os.environ, "GITHUB_TOKEN": TOKEN, "ILC2_DATA_ROOT": str(cls.tmp / "data"),
                   "ILC2_CONFIG_FILE": str(cls.tmp / "config.json"), "ILC2_REPOS_FILE": str(cls.tmp / "repos.csv"),
                   "ILC2_PSEUDONYM_KEY_FILE": str(cls.tmp / "key.txt"), "PYTHONDONTWRITEBYTECODE": "1"}
        # faults: 2nd search -> primary limit; 3rd repo-call -> 429; timeline of #2 -> dropped once; issue #5 -> 502 once
        MockGitHub.faults = {("/search/issues", 2): "403", ("/repos/small/lib", 1): "429",
                             ("/repos/small/lib/issues/2/timeline", 1): "drop",
                             ("/repos/small/lib/issues/6/timeline", 1): "502"}
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        if not os.environ.get("ILC2_KEEP_TEST_OUTPUT"):
            import shutil
            shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_script(self, script, *args, env=None, check=True):
        r = subprocess.run([PY, "-X", "utf8", str(SRC / script), *args], env=env or self.env,
                           capture_output=True, text=True, encoding="utf-8", timeout=300)
        if check and r.returncode != 0:
            self.fail(f"{script} failed ({r.returncode}):\n{r.stdout}\n{r.stderr}")
        return r

    def raw(self, *parts):
        return self.tmp / "data" / "raw" / "pilot" / Path(*parts)

    def test_0_no_token_stops(self):
        env = {k: v for k, v in self.env.items() if k != "GITHUB_TOKEN"}
        before = MockGitHub.counts.get("ALL", 0)
        r = self.run_script("collect_issues_v2.py", "--pilot", "--api-base", self.base, env=env, check=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("GITHUB_TOKEN is not set", r.stderr)
        self.assertEqual(MockGitHub.counts.get("ALL", 0), before, "no request may be sent without a token")

    def test_0b_full_collection_needs_approval_flag(self):
        r = self.run_script("collect_issues_v2.py", "--all", "--api-base", self.base, check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--approved-full-collection", r.stdout + r.stderr)
        r = self.run_script("collect_issues_v2.py", "--repos", "pending/repo", "--approved-full-collection",
                            "--dataset", "blocked", "--api-base", self.base, check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("without approval", r.stdout + r.stderr)

    def test_1_collect_build_validate(self):
        r1 = self.run_script("collect_issues_v2.py", "--pilot", "--api-base", self.base)
        self.assertIn("rate limit", r1.stdout)                       # 403 / 429 handled
        r2 = self.run_script("collect_events_v2.py", "--pilot", "--api-base", self.base)
        self.assertIn("network error", r2.stdout)                    # dropped connection retried

        # A-P1: no per-issue detail request at all
        detail = [k for k in MockGitHub.counts if re.fullmatch(r"/repos/[^/]+/[^/]+/issues/\d+", k)]
        self.assertEqual(detail, [], "no per-issue detail request may be sent")
        recs = [json.loads(l) for l in self.raw("issues", "small__lib.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(all(r["source"] == "search" and r["status"] == 200 for r in recs))
        self.assertTrue(all(r["issue"]["closed_by"] is None for r in recs))     # Search has no closed_by

        # rename followed; search used the new name; frame and sample
        meta = json.loads(self.raw("repositories", "oldorg__proj.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["full_name"], "mockorg/proj")
        self.assertTrue(meta["redirected"])
        fmeta = json.loads(self.raw("frames", "oldorg__proj.meta.json").read_text(encoding="utf-8"))
        self.assertEqual(fmeta["frame_size"], 30)                    # 2023 issues excluded, PR dropped
        self.assertEqual(fmeta["anomalies"]["pull_requests"], 1)
        self.assertTrue(any(s["action"] == "split" for s in fmeta["slices"]))   # March > limit 5
        sample = json.loads(self.raw("samples", "oldorg__proj.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["sample_size"], 10)
        self.assertEqual(sample["seed_string"], "20261112:999")
        import random
        numbers = sorted(json.loads(l)["number"] for l in self.raw("frames", "oldorg__proj.jsonl").read_text().splitlines())
        self.assertEqual(sorted(random.Random("20261112:999").sample(numbers, 10)), sample["numbers"])

        # pagination: issue 4 has 250 entries -> 3 pages; deleted issue -> timeline 404 recorded
        tls = {json.loads(l)["number"]: json.loads(l) for l in self.raw("timelines", "small__lib.jsonl").read_text(encoding="utf-8").splitlines()}
        self.assertEqual(tls[4]["pages"], 3)
        self.assertEqual(tls[4]["n_events"], 250)
        self.assertEqual(tls[3]["status"], 404)

        self.run_script("build_processed_v2.py", "--dataset", "pilot")
        self.run_script("validate_dataset_v2.py", "--dataset", "pilot")
        proc = self.tmp / "data" / "processed" / "pilot"
        import pandas as pd
        iss = pd.read_csv(proc / "issues_v2.csv").set_index(["full_name", "number"])
        lib = iss.loc["small/lib"]
        # landmarks
        self.assertEqual(lib.loc[1, "state_at_24h"], "closed")
        self.assertEqual(lib.loc[1, "state_at_48h"], "open")
        self.assertEqual(lib.loc[5, "state_at_24h_rule"], "closed_at_fallback")
        # closed_by derived from the timeline (actor of the last closed event); null when not derivable
        ev = pd.read_csv(proc / "events_v2.csv")
        last_close_actor = ev[(ev.full_name == "small/lib") & (ev.number == 1) & (ev.event == "closed")].sort_values("seq").iloc[-1]
        self.assertEqual(lib.loc[1, "closed_by_id_hash"], last_close_actor.actor_id_hash)
        self.assertEqual(lib.loc[1, "closed_by_bot_login"], "rustbot")
        self.assertEqual(lib.loc[1, "closed_by_source"], "timeline_last_closed_event")
        self.assertTrue(pd.isna(lib.loc[5, "closed_by_id_hash"]))     # closed without closed event
        self.assertTrue(pd.isna(lib.loc[5, "closed_by_source"]))
        self.assertTrue(pd.isna(lib.loc[2, "closed_by_id_hash"]))     # open issue
        # lifetime: primary closed_at - created_at; v1 control variant kept
        self.assertAlmostEqual(lib.loc[6, "lifetime_hours"], 3.0)
        self.assertAlmostEqual(lib.loc[6, "lifetime_v1_hours"], 3.0 + 100 / 3600, places=5)
        self.assertEqual(lib.loc[6, "lifetime_v1_source"], "last_closed_event")
        self.assertAlmostEqual(lib.loc[1, "lifetime_hours"], 60.0)
        self.assertAlmostEqual(lib.loc[5, "lifetime_hours"], 20.0)
        self.assertEqual(lib.loc[5, "lifetime_v1_source"], "closed_at")
        self.assertEqual(lib.loc[2, "state"], "open")                 # open: censored, nothing invented
        for col in ("closed_at", "lifetime_hours", "lifetime_v1_hours"):
            self.assertTrue(pd.isna(lib.loc[2, col]), col)
        self.assertTrue(pd.notna(lib.loc[2, "censored_at"]))
        labels = pd.read_csv(proc / "issue_labels_v2.csv")
        self.assertIn("needs, triage", set(labels.label))

        checks = pd.read_csv(self.tmp / "data" / "validation" / "pilot" / "checks.csv").set_index("check_id")
        for cid in ("T02", "T03", "T08", "T09", "T10", "T13", "L24F", "T14", "I19", "I20"):
            self.assertGreater(checks.loc[cid, "count"], 0, cid)
        self.assertEqual(lib.loc[6, "title"], "access request for <email>")
        for cid in ("I01", "I04", "I06", "I07", "I08", "I15", "I16", "I17", "I18", "T01", "T04",
                    "P01", "P02", "P03", "P04", "P05", "R01", "S05", "S06"):
            self.assertEqual(checks.loc[cid, "count"], 0, cid)

        # privacy: no token, no human login (incl. one ending with "bot"), no e-mail, no body anywhere
        for f in (self.tmp / "data").rglob("*"):
            if f.is_file():
                txt = f.read_text(encoding="utf-8", errors="replace")
                for forbidden in (TOKEN, "alice-human", "bob-human", "carlbot", "example.com", "example.org",
                                  "dana.person", "secret body"):
                    self.assertNotIn(forbidden, txt, f"{forbidden} in {f}")
        events_txt = (proc / "events_v2.csv").read_text(encoding="utf-8")
        self.assertIn("github-actions[bot]", events_txt)
        self.assertIn("rustbot", events_txt)

        # resume (issues): drop 3 records and leave a truncated line -> restored from Search, no detail calls
        ipath = self.raw("issues", "oldorg__proj.jsonl")
        lines = ipath.read_text(encoding="utf-8").splitlines(keepends=True)
        ipath.write_text("".join(lines[:-3]) + lines[-3][:25], encoding="utf-8")
        search_before = MockGitHub.counts.get("/search/issues", 0)
        r3 = self.run_script("collect_issues_v2.py", "--pilot", "--api-base", self.base)
        self.assertIn("removed an incomplete trailing record", r3.stdout)
        self.assertIn("issue records written 3", r3.stdout)
        self.assertGreater(MockGitHub.counts.get("/search/issues", 0), search_before)
        recs = [json.loads(l) for l in ipath.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sorted(r["number"] for r in recs), sample["numbers"])
        self.assertEqual(json.loads(self.raw("samples", "oldorg__proj.json").read_text(encoding="utf-8"))["numbers"],
                         sample["numbers"])                          # sample unchanged
        self.assertEqual([k for k in MockGitHub.counts if re.fullmatch(r"/repos/[^/]+/[^/]+/issues/\d+", k)], [])
        # complete repositories are skipped without any search
        search_before = MockGitHub.counts.get("/search/issues", 0)
        r4 = self.run_script("collect_issues_v2.py", "--pilot", "--api-base", self.base)
        self.assertIn("skipped", r4.stdout)
        self.assertEqual(MockGitHub.counts.get("/search/issues", 0), search_before)

        # resume (timelines): drop 2 records + truncated line -> exactly those refetched
        tpath = self.raw("timelines", "oldorg__proj.jsonl")
        tl_lines = tpath.read_text(encoding="utf-8").splitlines(keepends=True)
        t_dropped = sorted(json.loads(l)["number"] for l in tl_lines[-2:])
        tpath.write_text("".join(tl_lines[:-2]) + tl_lines[-2][:30], encoding="utf-8")
        before = {n: MockGitHub.counts.get(f"/repos/mockorg/proj/issues/{n}/timeline", 0) for n in sample["numbers"]}
        self.run_script("collect_events_v2.py", "--pilot", "--api-base", self.base)
        after = {n: MockGitHub.counts.get(f"/repos/mockorg/proj/issues/{n}/timeline", 0) for n in sample["numbers"]}
        self.assertEqual(sorted(n for n in sample["numbers"] if after[n] > before[n]), t_dropped)

    def test_2_search_pacing_is_3_seconds(self):
        sys.path.insert(0, str(SRC))
        import v2_common as c
        cfg = json.loads((EXT / "config" / "collection_config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["min_interval_seconds"]["search"], 3.0)
        self.assertNotIn("bot$", cfg["bot_login_patterns"])
        now = {"t": 1000.0}
        slept = []

        def fake_sleep(sec):
            slept.append(sec)
            now["t"] += sec

        old = os.environ.get("GITHUB_TOKEN")
        os.environ["GITHUB_TOKEN"] = TOKEN
        try:
            client = c.GitHubClient(cfg, "pacing", self.tmp / "data" / "raw" / "pacing" / "log.jsonl",
                                    api_base=self.base, sleep=fake_sleep, clock=lambda: now["t"])
            client._pace("search")
            now["t"] += 0.5
            client._pace("search")
            client._pace("core")
            now["t"] += 0.1
            client._pace("core")
        finally:
            if old is None:
                os.environ.pop("GITHUB_TOKEN")
            else:
                os.environ["GITHUB_TOKEN"] = old
        self.assertAlmostEqual(slept[0], 2.5)        # 3.0 s interval minus 0.5 s already elapsed
        self.assertAlmostEqual(slept[1], 0.65)       # core 0.75 s interval minus 0.1 s

    def test_3_redaction_of_uncertain_logins(self):
        root = self.tmp / "data" / "raw" / "redact"
        (root / "issues").mkdir(parents=True, exist_ok=True)
        (root / "timelines").mkdir(parents=True, exist_ok=True)

        def acc(login, typ, h):
            return {"bot_login": login, "id_hash": h, "type": typ}

        def line(r):
            return json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"

        issue_rec = {"number": 1, "status": 200, "issue": {"author": acc("carlbot", "User", "h1"),
                                                            "closed_by": acc("rustbot", "User", "h2"),
                                                            "title": "trybot access for erin.x@example.net"}}
        tl_rec = {"number": 1, "status": 200, "events": [
            {"event": "commented", "actor": acc("carlbot", "User", "h1")},
            {"event": "labeled", "actor": acc("github-actions[bot]", "Bot", "h3")},
            {"event": "closed", "actor": acc("rustbot", "User", "h2")}]}
        other = {"number": 2, "status": 200, "events": [{"event": "closed", "actor": acc(None, "User", "h4")}]}
        (root / "issues" / "x__y.jsonl").write_text(line(issue_rec), encoding="utf-8")
        (root / "timelines" / "x__y.jsonl").write_text(line(tl_rec) + line(other), encoding="utf-8")
        dry = self.run_script("redact_logins_v2.py", "--dataset", "redact")
        self.assertIn("total fields to redact: 2", dry.stdout)
        self.assertIn("e-mails to mask: 1", dry.stdout)
        self.assertIn("carlbot", (root / "issues" / "x__y.jsonl").read_text(encoding="utf-8"))   # dry run changes nothing
        self.run_script("redact_logins_v2.py", "--dataset", "redact", "--apply")
        i = json.loads((root / "issues" / "x__y.jsonl").read_text(encoding="utf-8"))
        t = [json.loads(l) for l in (root / "timelines" / "x__y.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertIsNone(i["issue"]["author"]["bot_login"])
        self.assertEqual(i["issue"]["author"]["id_hash"], "h1")              # hash and type kept
        self.assertEqual(i["issue"]["author"]["type"], "User")
        self.assertEqual(i["issue"]["closed_by"]["bot_login"], "rustbot")   # known bot kept
        self.assertEqual(i["issue"]["title"], "trybot access for <email>")
        self.assertEqual(i["issue"]["title_emails_masked"], 1)
        self.assertIsNone(t[0]["events"][0]["actor"]["bot_login"])
        self.assertEqual(t[0]["events"][1]["actor"]["bot_login"], "github-actions[bot]")
        self.assertEqual(line(t[1]), line(other))                            # other records byte-identical
        logs = list((self.tmp / "data" / "redaction" / "redact").glob("redaction_log_*.json"))
        self.assertEqual(len(logs), 1)
        log = logs[0].read_text(encoding="utf-8")
        self.assertNotIn("carlbot", log)                                    # logins never logged
        self.assertNotIn("example.net", log)                                # e-mails never logged
        self.assertEqual(json.loads(log)["total_fields_redacted"], 2)
        self.assertEqual(json.loads(log)["total_emails_masked"], 1)
        import shutil
        shutil.rmtree(root)                                                  # keep the privacy scan of test_1 meaningful


if __name__ == "__main__":
    unittest.main(verbosity=2)
