"""
Experimental re-analysis of RQ2 under the classification variants of
src/validate_issue_types.py. The results are EXPERIMENTAL: the extended rules
are not yet methodologically defended, and the original RQ2 results in
data/analysis_summary.csv, kruskal_results.csv and dunn_results.csv remain the
reference results.

For each variant (V0 original, V1 labels, V2 labels and titles, V3 labels and
titles without unconfirmed reports), the procedure of src/analyze_data.py is
applied unchanged, using its own functions: Unknown excluded, groups with at
least MIN_GROUP_SIZE issues, Kruskal-Wallis per metric with epsilon-squared,
Holm correction across the two metrics, and Dunn's test with Holm correction
for event_count if its adjusted p-value is below ALPHA. V0 must reproduce the
original result files exactly; the script stops otherwise.

Reads (read-only):
  data/issue_patterns.csv, data/classification_validation_issues.csv,
  data/kruskal_results.csv, data/dunn_results.csv
Writes (new files only):
  data/rq2_classification_sensitivity_counts.csv
  data/rq2_classification_sensitivity_descriptives.csv
  data/rq2_classification_sensitivity_kruskal.csv
  data/rq2_classification_sensitivity_dunn.csv
  data/rq2_classification_sensitivity_by_source.csv

Run from the project root, after src/validate_issue_types.py:
  .venv/Scripts/python.exe src/analyze_rq2_classification_sensitivity.py
"""

import sys

# Keep src/ free of __pycache__ when the project modules are imported.
sys.dont_write_bytecode = True

import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from analyze_data import (
    ALPHA,
    EXCLUDED_TYPES,
    MIN_GROUP_SIZE,
    calculate_dunn,
    calculate_kruskal,
    holm_correction,
    read_data,
)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

VARIANTS = {
    "type_v0": "V0 original (labels, existing mapping)",
    "type_v1": "V1 experimental (labels incl. type: docs)",
    "type_v2": "V2 experimental (labels and title prefixes)",
    "type_v3": "V3 experimental (V2 without unconfirmed reports)",
}
METRICS = ["event_count", "distinct_event_types"]
TOLERANCE = 1e-9


def read_csv(name):
    with (DATA / name).open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def grouped(rows, types, variant):
    groups = defaultdict(list)
    for row in rows:
        key = (row["repository"], row["issue_number"])
        groups[types[key][variant]].append(row)
    return groups


def analyse(groups):
    results = []
    for metric in METRICS:
        result = calculate_kruskal(groups, metric)
        if result is not None:
            results.append(result)

    for result, adjusted in zip(results, holm_correction([r["p_value"] for r in results])):
        result["holm_adjusted_p"] = adjusted

    event = next((r for r in results if r["column"] == "event_count"), None)
    dunn = []
    if event is not None and event["holm_adjusted_p"] < ALPHA:
        dunn = calculate_dunn(event["groups"])
    return results, dunn


def verify_original(results, dunn):
    stored = {row["metric"]: row for row in read_csv("kruskal_results.csv")}
    for result in results:
        reference = stored[result["column"]]
        for ours, theirs in [("statistic", "kruskal_h"), ("p_value", "p_value"),
                             ("holm_adjusted_p", "holm_adjusted_p"),
                             ("epsilon_squared", "epsilon_squared")]:
            if abs(result[ours] - float(reference[theirs])) > TOLERANCE:
                raise AssertionError(f"V0 differs from kruskal_results.csv: {ours}")

    reference = {(r["issue_type_a"], r["issue_type_b"]): r for r in read_csv("dunn_results.csv")}
    if len(reference) != len(dunn):
        raise AssertionError("V0 differs from dunn_results.csv: number of pairs")
    for row in dunn:
        stored_row = reference[(row["type_a"], row["type_b"])]
        if abs(row["holm_adjusted_p"] - float(stored_row["holm_adjusted_p"])) > TOLERANCE:
            raise AssertionError("V0 differs from dunn_results.csv")


def write_csv(name, rows):
    with (DATA / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = read_data()
    types = {
        (row["repository"], row["issue_number"]): row
        for row in read_csv("classification_validation_issues.csv")
    }

    counts, descriptives, kruskal_rows, dunn_rows, sources = [], [], [], [], []

    for variant, label in VARIANTS.items():
        groups = grouped(rows, types, variant)
        results, dunn = analyse(groups)

        if variant == "type_v0":
            verify_original(results, dunn)

        for issue_type in sorted(groups):
            members = groups[issue_type]
            repos = Counter(row["repository"] for row in members)
            top_repo, top_count = repos.most_common(1)[0]
            counts.append({
                "variant": variant,
                "variant_label": label,
                "issue_type": issue_type,
                "issues": len(members),
                "in_statistical_tests": issue_type not in EXCLUDED_TYPES
                and len(members) >= MIN_GROUP_SIZE,
                "largest_repository": top_repo,
                "largest_repository_share_percent": 100 * top_count / len(members),
                "repositories": "; ".join(f"{r}={c}" for r, c in sorted(repos.items())),
            })
            events = [row["event_count"] for row in members]
            distinct = [row["distinct_event_types"] for row in members]
            descriptives.append({
                "variant": variant,
                "issue_type": issue_type,
                "issues": len(members),
                "mean_events": statistics.mean(events),
                "median_events": statistics.median(events),
                "mean_distinct_event_types": statistics.mean(distinct),
                "median_distinct_event_types": statistics.median(distinct),
            })

        for result in results:
            kruskal_rows.append({
                "variant": variant,
                "variant_label": label,
                "metric": result["column"],
                "groups_included": "; ".join(
                    f"{g}={len(v)}" for g, v in result["groups"].items()),
                "total_observations": result["total_n"],
                "kruskal_h": result["statistic"],
                "p_value": result["p_value"],
                "holm_adjusted_p": result["holm_adjusted_p"],
                "significant": result["holm_adjusted_p"] < ALPHA,
                "epsilon_squared": result["epsilon_squared"],
                "reference_result": variant == "type_v0",
            })

        for row in dunn:
            dunn_rows.append({
                "variant": variant,
                "issue_type_a": row["type_a"],
                "issue_type_b": row["type_b"],
                "sample_size_a": row["n_a"],
                "sample_size_b": row["n_b"],
                "mean_rank_a": row["mean_rank_a"],
                "mean_rank_b": row["mean_rank_b"],
                "z_statistic": row["z_value"],
                "p_value": row["p_value"],
                "holm_adjusted_p": row["holm_adjusted_p"],
                "significant": row["significant"],
            })

    # Do issues typed from titles look like issues typed from labels?
    for variant in ("type_v2", "type_v3"):
        for row in rows:
            row["_source"] = types[(row["repository"], row["issue_number"])]
        split = defaultdict(list)
        for row in rows:
            info = row["_source"]
            issue_type = info[variant]
            if issue_type == "Unknown":
                continue
            source = "label" if info["source"] == "maintainer label" else "title"
            split[(issue_type, source)].append(row)
        for (issue_type, source), members in sorted(split.items()):
            patterns = [types[(m["repository"], m["issue_number"])] for m in members]
            sources.append({
                "variant": variant,
                "issue_type": issue_type,
                "type_source": source,
                "issues": len(members),
                "median_events": statistics.median(m["event_count"] for m in members),
                "median_distinct_event_types": statistics.median(
                    m["distinct_event_types"] for m in members),
                "share_with_label_event_percent": 100 * sum(
                    "LABEL" in m["pattern"].split(" -> ") for m in members) / len(members),
                "unconfirmed_flagged": sum(p["unconfirmed_flag"] == "True" for p in patterns),
            })

    write_csv("rq2_classification_sensitivity_counts.csv", counts)
    write_csv("rq2_classification_sensitivity_descriptives.csv", descriptives)
    write_csv("rq2_classification_sensitivity_kruskal.csv", kruskal_rows)
    write_csv("rq2_classification_sensitivity_dunn.csv", dunn_rows)
    write_csv("rq2_classification_sensitivity_by_source.csv", sources)

    print("V0 reproduces kruskal_results.csv and dunn_results.csv: OK\n")
    for row in kruskal_rows:
        print(f"{row['variant']} {row['metric']:21} n={row['total_observations']:3} "
              f"H={row['kruskal_h']:7.3f} p={row['p_value']:.4g} "
              f"Holm={row['holm_adjusted_p']:.4g} eps2={row['epsilon_squared']:.3f} "
              f"| {row['groups_included']}")
    print("\nSignificant Dunn pairs (Holm):")
    for variant in VARIANTS:
        pairs = [f"{r['issue_type_a']}-{r['issue_type_b']} "
                 f"(z={r['z_statistic']:.2f}, p={r['holm_adjusted_p']:.3f})"
                 for r in dunn_rows if r["variant"] == variant and r["significant"]]
        tested = sum(r["variant"] == variant for r in dunn_rows)
        print(f"  {variant}: {tested} pairs tested; significant: {pairs}")
    print("\nBy source:")
    for row in sources:
        print(f"  {row['variant']} {row['issue_type']:13} {row['type_source']:5} "
              f"n={row['issues']:3} median_events={row['median_events']} "
              f"label_event={row['share_with_label_event_percent']:.0f}% "
              f"unconfirmed={row['unconfirmed_flagged']}")
    print("\nLargest repository share per type:")
    for row in counts:
        if row["issue_type"] != "Unknown":
            print(f"  {row['variant']} {row['issue_type']:13} n={row['issues']:3} "
                  f"{row['largest_repository']} {row['largest_repository_share_percent']:.0f}%")


if __name__ == "__main__":
    main()
