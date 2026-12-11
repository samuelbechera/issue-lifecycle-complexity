"""
Shared code for the statistical analysis of dataset v2 (RQ1-RQ3 + supplementary).

* paths (inputs read-only, outputs only under extension_v2/),
* integrity checks (original v1 files, CHECKSUMS of the processed inputs),
* event normalisation: the v1 function `normalize_event_type` from
  src/build_patterns.py is imported unchanged; v2 adds explicit handling of
  event types that did not exist in v1 (documented in METRIC_DEFINITIONS.md),
* lifecycle reconstruction with explicit cut-off rules,
* small statistical helpers (Holm, epsilon^2, Fisher z, bootstrap),
* the common figure style.

Nothing here writes outside extension_v2/.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
import pandas as pd

ANALYSIS = Path(__file__).resolve().parent.parent          # extension_v2/analysis
EXT = ANALYSIS.parent                                        # extension_v2
PROJECT = EXT.parent
PROC = EXT / "data" / "processed" / "full"
RAW = EXT / "data" / "raw" / "full"
RESULTS = EXT / "results"
FIGURES = EXT / "figures"
V1_SRC = PROJECT / "src"
V1_DATA = PROJECT / "data"

SEED = 20261112
N_BOOT = 2000
N_PERM = 10000
ALPHA = 0.05
MIN_GROUP = 20            # smallest group compared in RQ2 / pattern tests
CLOSE_TOLERANCE_S = 5     # closed entries within +-5 s of closed_at = the final closure

sys.path.insert(0, str(V1_SRC))
from build_patterns import (  # noqa: E402  (v1, imported unchanged, read-only)
    AUXILIARY_EVENTS as V1_AUX, LIFECYCLE_EVENTS as V1_LIFECYCLE, normalize_event_type as v1_normalize)

# ---------------------------------------------------------------- v2 event sets
# v1 problem N3: project-v2 names were not mapped onto the names in LIFECYCLE_EVENTS.
V2_RENAME = {"ADDED_TO_PROJECT_V2": "ADDED_TO_PROJECT",
             "PROJECT_V2_ITEM_STATUS_CHANGED": "PROJECT_STATUS_CHANGED",
             "REMOVED_FROM_PROJECT_V2": "OTHER"}          # v1 mapped removed_from_project -> OTHER
# event types absent from the v1 data; classified explicitly in v2
V2_EXTRA_LIFECYCLE = {"ISSUE_TYPE_CHANGED", "ISSUE_TYPE_REMOVED", "UNMARKED_AS_DUPLICATE",
                      "PARENT_ISSUE_ADDED", "PARENT_ISSUE_REMOVED", "SUB_ISSUE_ADDED",
                      "SUB_ISSUE_REMOVED", "ISSUE_FIELD_ADDED"}
V2_EXTRA_AUX = {"CONVERTED_FROM_DRAFT"}
LIFECYCLE = set(V1_LIFECYCLE) | V2_EXTRA_LIFECYCLE
AUX = set(V1_AUX) | V2_EXTRA_AUX


def v2_normalize(raw: str) -> str:
    n = v1_normalize(raw)
    return V2_RENAME.get(n, n)


# ---------------------------------------------------------------- integrity
def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def matches(path: Path, digest: str) -> bool:
    """SHA-256 comparison that does not depend on the line endings git writes on checkout."""
    raw = Path(path).read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    return digest in {hashlib.sha256(x).hexdigest() for x in (raw, lf, lf.replace(b"\n", b"\r\n"))}


def check_inputs() -> dict:
    """Verify the v1 code and data this analysis depends on and the CHECKSUMS of the processed inputs.

    docs/v1_dependencies.sha256 holds the SHA-256 (with LF line endings) of src/ and data/ of the first study."""
    n, changed = 0, []
    for line in (EXT / "docs" / "v1_dependencies.sha256").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            digest, rel = line.split(None, 1)
            n += 1
            if not (PROJECT / rel).exists() or not matches(PROJECT / rel, digest):
                changed.append(rel)
    if changed:
        sys.exit(f"ORIGINAL FILES CHANGED: {changed}")
    bad = []
    for line in (PROC / "CHECKSUMS.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(None, 1)
        if not matches(PROC / name.strip(), digest):
            bad.append(name)
    if bad:
        sys.exit(f"PROCESSED INPUTS DO NOT MATCH CHECKSUMS: {bad}")
    return {"v1_dependencies_unchanged": n, "processed_checksums_ok": True}


def out_dir(*parts) -> Path:
    p = (RESULTS.joinpath(*parts)).resolve()
    if EXT.resolve() not in p.parents:
        raise PermissionError(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


def fig_dir(*parts) -> Path:
    p = (FIGURES.joinpath(*parts)).resolve()
    if EXT.resolve() not in p.parents:
        raise PermissionError(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


def environment() -> dict:
    import scipy, matplotlib, statsmodels, lifelines
    return {"python": sys.version.split()[0], "platform": platform.platform(), "pandas": pd.__version__,
            "numpy": np.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__,
            "statsmodels": statsmodels.__version__, "lifelines": lifelines.__version__, "seed": SEED}


# ---------------------------------------------------------------- loading
def load():
    iss = pd.read_csv(PROC / "issues_v2.csv")
    ev = pd.read_csv(PROC / "events_v2.csv", low_memory=False).assign(collection_pass=1)
    # second collection pass: cross-references (src/collect_crossrefs_v2.py, src/build_crossrefs_v2.py)
    if (PROC / "crossrefs_v2.csv").exists():
        ev = pd.concat([ev, pd.read_csv(PROC / "crossrefs_v2.csv", low_memory=False)], ignore_index=True)
    repos = pd.read_csv(PROC / "repositories_v2.csv")
    labels = pd.read_csv(PROC / "issue_labels_v2.csv")
    for c in ("created_at", "closed_at", "censored_at", "updated_at", "last_closed_event_at", "timeline_collected_at"):
        iss[c] = pd.to_datetime(iss[c], utc=True, errors="coerce")
    ev["ts"] = pd.to_datetime(ev["timestamp"], utc=True, errors="coerce")
    ev["norm"] = ev["event"].map(v2_normalize)
    ev["norm_v1"] = ev["event"].map(v1_normalize)
    ev["is_bot"] = (ev["actor_type"] == "Bot") | ev["actor_bot_login"].notna()
    return iss, ev, repos, labels


# ---------------------------------------------------------------- reconstruction
def reconstruct(issue, events: pd.DataFrame, rule: str = "v2"):
    """Lifecycle sequence of one issue.

    rule "v2" (primary):
      * events with created_at <= ts are used (2 events before creation are dropped),
      * closed issues: cut-off = closed_at; events after closed_at are post-closure,
        `closed` entries within +-5 s of closed_at are the final closure (merged into
        the final CLOSE token), earlier `closed` entries stay as CLOSE tokens,
      * open issues: all events up to collection; the sequence ends with OPEN,
      * ties: stable order by (timestamp, API position `seq`), as in v1,
      * normalisation: v2_normalize (v1 + project-v2 names fixed).
    rule "v1": cut-off = last `closed` event (else closed_at), v1 normalisation.
    Returns (tokens_between, final_token, post_close_count).
    """
    created = issue.created_at
    e = events[events.ts >= created].sort_values(["ts", "seq"], kind="stable")
    norm_col = "norm" if rule == "v2" else "norm_v1"
    if issue.state == "closed":
        if rule == "v2":
            cut = issue.closed_at
            lo = cut - pd.Timedelta(seconds=CLOSE_TOLERANCE_S)
            hi = cut + pd.Timedelta(seconds=CLOSE_TOLERANCE_S)
            final_mask = (e.event == "closed") & (e.ts >= lo) & (e.ts <= hi)
            keep = (e.ts <= cut) & ~final_mask
            post = int(((e.ts > cut) & ~final_mask).sum())
        else:
            closes = e[e.event == "closed"]
            cut = closes.ts.max() if len(closes) else issue.closed_at
            final_mask = (e.event == "closed") & (e.ts == cut)
            keep = (e.ts <= cut) & ~final_mask
            post = int((e.ts > cut).sum())
        return list(e.loc[keep, norm_col]), "CLOSE", post, e.loc[keep]
    return list(e[norm_col]), "OPEN", 0, e


def pattern_string(tokens, final) -> str:
    return " -> ".join(["CREATE", *tokens, final])


def collapse(tokens):
    out = []
    for t in tokens:
        if not out or out[-1] != t:
            out.append(t)
    return out


def entropy_bits(types) -> float:
    c = Counter(types)
    n = sum(c.values())
    if n == 0:
        return 0.0
    return float(-sum((k / n) * math.log2(k / n) for k in c.values()))


# ---------------------------------------------------------------- statistics
def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    m = len(p)
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj


def epsilon_squared(H, n, k):
    return max(0.0, (H - k + 1) / (n - k)) if n > k else float("nan")


def fisher_ci(r, n, alpha=0.05):
    from scipy.stats import norm
    if n <= 3 or not np.isfinite(r) or abs(r) >= 1:
        return (float("nan"), float("nan"))
    z, se = np.arctanh(r), 1 / math.sqrt(n - 3)
    q = norm.ppf(1 - alpha / 2)
    return (float(np.tanh(z - q * se)), float(np.tanh(z + q * se)))


def md_table(df: pd.DataFrame, floatfmt: dict | None = None, default_digits: int = 3) -> str:
    floatfmt = floatfmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |",
             "|" + "|".join("---:" if pd.api.types.is_numeric_dtype(df[c]) else "---" for c in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if v is None or (isinstance(v, float) and not np.isfinite(v)):
                cells.append("")
            elif isinstance(v, (float, np.floating)):
                d = floatfmt.get(c, default_digits)
                cells.append(f"{v:,.{d}f}".replace(",", " "))
            elif isinstance(v, (int, np.integer)):
                cells.append(f"{int(v):,}".replace(",", " "))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)),
                    encoding="utf-8")


# ---------------------------------------------------------------- figure style
PALETTE = {"blue": "#2a78d6", "orange": "#eb6834", "aqua": "#1baf7a", "yellow": "#eda100",
           "magenta": "#e87ba4", "green": "#008300", "violet": "#6250d6", "red": "#e34948"}
CATEGORICAL = [PALETTE["blue"], PALETTE["orange"], PALETTE["aqua"]]           # all-pairs safe
SEQUENTIAL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"


def style():
    import matplotlib as mpl
    mpl.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK2,
        "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
        "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False, "lines.linewidth": 2, "savefig.dpi": 300, "font.family": "DejaVu Sans",
    })


STRATUM_ABBR = {"JavaScript/TypeScript": "JS/TS", "Python": "Py", "Java": "Java", "C++": "C++", "Go": "Go", "Rust": "Rust"}


def footnote(fig, text):
    """Remember the source / filter / n note; save() places it below everything that was drawn."""
    fig._ilc2_footnote = text


def save(fig, path: Path):
    import textwrap
    note = getattr(fig, "_ilc2_footnote", None)
    if note:
        fig.canvas.draw()
        bb = fig.get_tightbbox(fig.canvas.get_renderer())          # inches, includes rotated tick labels
        y = bb.y0 / fig.get_figheight() - 0.015
        x = max(bb.x0 / fig.get_figwidth(), 0.0)
        width = int(fig.get_figwidth() * 17)
        fig.text(x, y, "\n".join(textwrap.wrap(note, width)), ha="left", va="top", fontsize=7, color=INK2)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight")
