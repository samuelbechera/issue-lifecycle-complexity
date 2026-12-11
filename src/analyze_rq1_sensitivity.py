"""
Sensitivity analysis for RQ1: are the most common lifecycle patterns stable
under simpler pattern definitions?

The original patterns in data/issue_patterns.csv (built by build_patterns.py)
are the starting point; they are read, never rewritten. Each variant applies
transformations to the token sequence of an original pattern:

  original       the pattern as reconstructed by build_patterns.py
  collapsed      consecutive repeats of the same event type are merged into
                 one event (for example COMMENT -> COMMENT becomes COMMENT)
  no_aux         MENTION and SUBSCRIBE events are removed
  both           MENTION and SUBSCRIBE are removed first, then consecutive
                 repeats are merged, so that repeats that become adjacent
                 after the removal are also merged
  supplementary  as "both", but all auxiliary event types of build_patterns.py
                 are removed. Not requested; reported separately to show the
                 effect of the remaining auxiliary events (mainly REFERENCE)

All other reconstruction rules are inherited unchanged: chronological order,
events after the final closure excluded, CREATE first and the final CLOSE last.
CREATE and CLOSE are never removed. Merging can join two adjacent CLOSE events
into one CLOSE; the number of such issues is reported.

Reads (read-only): data/issue_patterns.csv
Writes (new files only):
  data/rq1_sensitivity_issue_patterns.csv
  data/rq1_sensitivity_summary.csv
  data/rq1_sensitivity_top_patterns.csv
  data/rq1_sensitivity_stability.csv
  data/figures/rq1_sensitivity_top_patterns.png

Run from the project root:
  .venv/Scripts/python.exe src/analyze_rq1_sensitivity.py
"""

import sys

# Keep src/ free of __pycache__ when the project modules are imported.
sys.dont_write_bytecode = True

import csv
import textwrap
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from build_patterns import AUXILIARY_EVENTS

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIGURES = DATA / "figures"

SEPARATOR = " -> "
REMOVED_EVENTS = {"MENTION", "SUBSCRIBE"}
TOP = 10

VARIANTS = ["original", "collapsed", "no_aux", "both", "supplementary"]
REQUESTED = ["original", "collapsed", "no_aux", "both"]

TITLES = {
    "original": "Original patterns",
    "collapsed": "Consecutive repeats merged",
    "no_aux": "MENTION and SUBSCRIBE removed",
    "both": "Both modifications",
    "supplementary": "All auxiliary events removed and repeats merged",
}

# Single-series bars use one hue; text stays in neutral ink.
BAR_COLOR = "#2a78d6"
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRID = "#e4e3df"


def collapse(tokens):
    merged = []
    for token in tokens:
        if not merged or merged[-1] != token:
            merged.append(token)
    return merged


def remove(tokens, events):
    return [token for token in tokens if token not in events]


def transform(pattern):
    tokens = pattern.split(SEPARATOR)
    return {
        "original": tokens,
        "collapsed": collapse(tokens),
        "no_aux": remove(tokens, REMOVED_EVENTS),
        "both": collapse(remove(tokens, REMOVED_EVENTS)),
        "supplementary": collapse(remove(tokens, AUXILIARY_EVENTS)),
    }


def ranked(counter):
    """Most frequent first; ties broken alphabetically for determinism."""
    return sorted(counter.items(), key=lambda item: (-item[1], item[0]))


def read_issues():
    with (DATA / "issue_patterns.csv").open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def build_rows(issues):
    rows = []
    joined_closes = 0

    for issue in issues:
        variants = transform(issue["pattern"])

        for name, tokens in variants.items():
            if tokens[0] != "CREATE" or tokens[-1] != "CLOSE":
                raise ValueError(f"{name} breaks CREATE/CLOSE: {issue['pattern']}")
            if tokens.count("CREATE") != 1:
                raise ValueError(f"{name} changes CREATE: {issue['pattern']}")

        if variants["original"].count("CLOSE") != variants["both"].count("CLOSE"):
            joined_closes += 1

        row = {
            "repository": issue["repository"],
            "issue_number": issue["issue_number"],
        }
        for name in VARIANTS:
            row[f"pattern_{name}"] = SEPARATOR.join(variants[name])
        for name in VARIANTS:
            row[f"length_{name}"] = len(variants[name])
        rows.append(row)

    return rows, joined_closes


def summarize(rows, joined_closes):
    total = len(rows)
    summary = []
    tops = {}

    for name in VARIANTS:
        counts = Counter(row[f"pattern_{name}"] for row in rows)
        order = ranked(counts)
        tops[name] = order
        singletons = sum(count == 1 for count in counts.values())
        changed = sum(
            row[f"pattern_{name}"] != row["pattern_original"] for row in rows
        )

        summary.append({
            "variant": name,
            "requested": name in REQUESTED,
            "issues": total,
            "distinct_patterns": len(counts),
            "patterns_occurring_once": singletons,
            "issues_with_unique_pattern_percent": 100 * singletons / total,
            "issues_with_changed_pattern": changed,
            "mean_pattern_length": sum(row[f"length_{name}"] for row in rows) / total,
            "rank_1_pattern": order[0][0],
            "rank_1_percent": 100 * order[0][1] / total,
            "top_2_coverage_percent": 100 * sum(c for _, c in order[:2]) / total,
            "top_5_coverage_percent": 100 * sum(c for _, c in order[:5]) / total,
            "top_10_coverage_percent": 100 * sum(c for _, c in order[:10]) / total,
            "issues_with_joined_close_events": joined_closes if name in ("collapsed", "both", "supplementary") else 0,
        })

    return summary, tops


def top_rows(tops, total):
    rows = []
    for name in VARIANTS:
        for rank, (pattern, count) in enumerate(tops[name][:TOP], start=1):
            rows.append({
                "variant": name,
                "rank": rank,
                "pattern": pattern,
                "issues": count,
                "percent": 100 * count / total,
            })
    return rows


def stability_rows(tops):
    """Where do the ten most frequent original patterns end up?"""
    rows = []
    original_top = [pattern for pattern, _ in tops["original"][:TOP]]

    for rank, pattern in enumerate(original_top, start=1):
        row = {
            "original_rank": rank,
            "original_pattern": pattern,
            "original_issues": dict(tops["original"])[pattern],
        }
        mapped = transform(pattern)

        for name in VARIANTS[1:]:
            target = SEPARATOR.join(mapped[name])
            positions = {p: i for i, (p, _) in enumerate(tops[name], start=1)}
            row[f"{name}_pattern"] = target
            row[f"{name}_rank"] = positions[target]
            row[f"{name}_issues"] = dict(tops[name])[target]

        rows.append(row)

    return rows


def add_overlap(summary, tops):
    """Jaccard similarity of each variant's top-k set with the original top-k."""
    for item in summary:
        for k in (2, 5, 10):
            base = {p for p, _ in tops["original"][:k]}
            other = {p for p, _ in tops[item["variant"]][:k]}
            item[f"top_{k}_jaccard_vs_original"] = len(base & other) / len(base | other)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def label(pattern):
    text = pattern.replace(SEPARATOR, " → ")
    return "\n".join(textwrap.wrap(text, 38, break_on_hyphens=False))


def plot(tops, total):
    plt.rcParams.update({
        "font.size": 8,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_SECONDARY,
        "xtick.color": TEXT_SECONDARY,
        "ytick.color": TEXT_PRIMARY,
    })

    figure, axes = plt.subplots(2, 2, figsize=(11, 9.5))
    limit = max(100 * tops[name][0][1] / total for name in REQUESTED) * 1.22

    for axis, name in zip(axes.flat, REQUESTED):
        items = tops[name][:TOP]
        shares = [100 * count / total for _, count in items][::-1]
        names = [label(pattern) for pattern, _ in items][::-1]
        positions = range(len(items))

        axis.barh(positions, shares, color=BAR_COLOR, height=0.62)
        axis.set_yticks(list(positions), names, fontsize=6.6)
        axis.set_xlim(0, limit)
        axis.set_title(TITLES[name], fontsize=9.5, color=TEXT_PRIMARY, loc="left")
        axis.set_xlabel("Share of the 681 issues (%)")
        axis.grid(axis="x", color=GRID, linewidth=0.6)
        axis.set_axisbelow(True)
        axis.tick_params(axis="y", length=0)

        for side in ("top", "right", "left"):
            axis.spines[side].set_visible(False)

        for position, share, (_, count) in zip(positions, shares, items[::-1]):
            axis.text(share + limit * 0.01, position, f"{share:.1f}% ({count})",
                      va="center", fontsize=6.6, color=TEXT_SECONDARY)

    figure.tight_layout(h_pad=2.2, w_pad=2.0)
    output = FIGURES / "rq1_sensitivity_top_patterns.png"
    figure.savefig(output, dpi=300, bbox_inches="tight", metadata={"Software": None})
    plt.close(figure)
    return output


def main():
    issues = read_issues()
    rows, joined_closes = build_rows(issues)
    summary, tops = summarize(rows, joined_closes)
    add_overlap(summary, tops)
    total = len(rows)

    write_csv(DATA / "rq1_sensitivity_issue_patterns.csv", rows)
    write_csv(DATA / "rq1_sensitivity_summary.csv", summary)
    write_csv(DATA / "rq1_sensitivity_top_patterns.csv", top_rows(tops, total))
    write_csv(DATA / "rq1_sensitivity_stability.csv", stability_rows(tops))
    figure = plot(tops, total)

    for item in summary:
        print(
            f"\n[{item['variant']}] distinct={item['distinct_patterns']} "
            f"once={item['patterns_occurring_once']} "
            f"({item['issues_with_unique_pattern_percent']:.1f}% of issues) "
            f"changed={item['issues_with_changed_pattern']} "
            f"top2={item['top_2_coverage_percent']:.1f}% "
            f"top5={item['top_5_coverage_percent']:.1f}% "
            f"top10={item['top_10_coverage_percent']:.1f}% "
            f"mean_len={item['mean_pattern_length']:.2f} "
            f"jaccard top5={item['top_5_jaccard_vs_original']:.3f} "
            f"top10={item['top_10_jaccard_vs_original']:.3f}"
        )
        for rank, (pattern, count) in enumerate(tops[item["variant"]][:TOP], start=1):
            print(f"  {rank:2}. {count:3} ({100 * count / total:4.1f}%) {pattern}")

    print(f"\nIssues whose merged pattern joins two CLOSE events: {joined_closes}")
    print("\nOriginal top 10 -> rank in each variant")
    for row in stability_rows(tops):
        print("  ", {k: (round(v, 3) if isinstance(v, float) else v)
                     for k, v in row.items() if not k.endswith("_pattern")})
    print(f"\nSaved CSV files and {figure.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
