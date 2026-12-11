"""
Validation of the issue type classification (RQ2), without changing it.

The existing classification of src/classify_issues.py is reproduced and then
extended, on an in-memory copy of the data, by transparent rules. Every issue
receives a status and a reason. Experimental classification variants are
written next to the original type; the original data are never rewritten.

Rules, applied in this order (first match wins)
-----------------------------------------------
R1  Existing label mapping (LABEL_MAPPING of classify_issues.py) gives exactly
    one type: unambiguous, source = maintainer label (original rule).
R2  Existing label mapping gives more than one type: ambiguous (conflict).
R3  New explicit type label (NEW_LABEL_MAPPING) gives exactly one type:
    unambiguous, source = maintainer label (new rule).
R4  A type-like label whose meaning is not one of the five types
    (AMBIGUOUS_LABELS): ambiguous.
R5  The title starts with an explicit type prefix (TITLE_PREFIX_TYPES), such as
    "Bug:" or "[Docs]":
      - if a label marks the issue as invalid (INVALIDATING_LABELS): ambiguous;
      - otherwise: unambiguous, source = reporter title. Issues with a label
        signalling that the report is unconfirmed (UNCONFIRMED_LABELS) are
        flagged, because the type was declared by the reporter and not
        confirmed by maintainers.
R6  The title starts with a prefix that suggests, but does not determine, a
    type (AMBIGUOUS_PREFIXES or an error name such as "TypeError:"): ambiguous.
R7  Anything else: unclassifiable from the available metadata.

No type is assigned from free text other than an explicit prefix at the start
of the title. Issue bodies and discussions were not collected and are not used.

Experimental variants
---------------------
V0  original classification (R1 only), identical to data/issues.csv
V1  V0 + R3                                   (labels only)
V2  V1 + R5                                   (labels and titles)
V3  V1 + R5 without issues flagged as unconfirmed

Manual review sample
--------------------
A stratified random sample (fixed seed) is drawn for human review. Its
manual_type column is empty and every row is marked "unverified": the sample
has NOT been reviewed. Automatic types must not be reported as verified.

Reads (read-only): data/issues.csv
Writes (new files only):
  data/classification_validation_issues.csv
  data/classification_validation_summary.csv
  data/classification_title_rule_agreement.csv
  data/classification_manual_review_sample.csv
  docs/classification_validation_examples.md

Run from the project root:
  .venv/Scripts/python.exe src/validate_issue_types.py
"""

import sys

# Keep src/ free of __pycache__ when the project modules are imported.
sys.dont_write_bytecode = True

import csv
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from classify_issues import LABEL_MAPPING, classify_issue

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"

SEED = 20261109
SAMPLE_PER_STRATUM = 15
EXAMPLES_PER_STATUS = 6

# R3: explicit type labels that the original mapping does not cover.
NEW_LABEL_MAPPING = {
    "type: docs": "Documentation",
}

# R4: type-like labels that do not determine one of the five types.
AMBIGUOUS_LABELS = {
    "type: proposal": "a proposal may be a Feature or an Enhancement",
}

# R5: explicit type prefixes at the start of the title.
TITLE_PREFIX_TYPES = {
    "bug": "Bug",
    "devtools bug": "Bug",
    "compiler bug": "Bug",
    "doc": "Documentation",
    "docs": "Documentation",
    "documentation": "Documentation",
    "feature": "Feature",
    "feature request": "Feature",
    "feature suggestion": "Feature",
    "fr": "Feature",
}

# R6: prefixes that hint at, but do not determine, a type.
AMBIGUOUS_PREFIXES = {
    "proposal": "a proposal may be a Feature or an Enhancement",
    "rfc": "a request for comments has no determined type",
    "discussion": "a discussion is not one of the five types",
    "fix": "describes a change rather than the type of the report",
    "potential issue": "the reporter is unsure whether it is a bug",
    "request for clarification": "may be a Question or a Documentation issue",
}
ERROR_PREFIX = re.compile(r"(error|exception|deadlock|leak)$")

INVALIDATING_LABELS = {"invalid", "spam", "rejected ai"}
UNCONFIRMED_LABELS = {
    "status: unconfirmed",
    "status: needs information",
    "awaiting author response",
}

PREFIX = re.compile(r"^\s*(?:\[([^\]]{1,40})\]|([^:\[\]]{1,40}?)\s*:)")

GROUPS = {
    "unambiguous_label_original": "unambiguous",
    "unambiguous_label_new_rule": "unambiguous",
    "unambiguous_title_prefix": "unambiguous",
    "ambiguous_conflicting_labels": "ambiguous",
    "ambiguous_label": "ambiguous",
    "ambiguous_title_prefix": "ambiguous",
    "ambiguous_title_invalid_label": "ambiguous",
    "unclassifiable": "unclassifiable",
}


def labels_of(issue):
    return [
        label.strip().lower()
        for label in issue["labels"].split(",")
        if label.strip()
    ]


def title_prefix(title):
    match = PREFIX.match(title)
    if not match:
        return ""
    text = match.group(1) or match.group(2)
    return re.sub(r"\s+", " ", text.strip().lower())


def evaluate(issue):
    labels = labels_of(issue)
    prefix = title_prefix(issue["title"])
    original = {LABEL_MAPPING[l] for l in labels if l in LABEL_MAPPING}
    new = {NEW_LABEL_MAPPING[l] for l in labels if l in NEW_LABEL_MAPPING}
    ambiguous_labels = [l for l in labels if l in AMBIGUOUS_LABELS]
    invalidating = [l for l in labels if l in INVALIDATING_LABELS]
    unconfirmed = [l for l in labels if l in UNCONFIRMED_LABELS]

    result = {
        "title_prefix": prefix,
        "title_prefix_type": TITLE_PREFIX_TYPES.get(prefix, ""),
        "unconfirmed_flag": bool(unconfirmed),
        "proposed_type": "",
        "source": "",
    }

    if len(original) == 1:
        result.update(rule="R1", status="unambiguous_label_original",
                      proposed_type=original.pop(), source="maintainer label",
                      reason="existing label mapping")
    elif len(original) > 1:
        result.update(rule="R2", status="ambiguous_conflicting_labels",
                      reason="labels map to " + ", ".join(sorted(original)))
    elif len(new) == 1:
        result.update(rule="R3", status="unambiguous_label_new_rule",
                      proposed_type=new.pop(), source="maintainer label",
                      reason="new explicit type label")
    elif ambiguous_labels:
        result.update(rule="R4", status="ambiguous_label",
                      reason=f"'{ambiguous_labels[0]}': "
                             + AMBIGUOUS_LABELS[ambiguous_labels[0]])
    elif prefix in TITLE_PREFIX_TYPES and invalidating:
        result.update(rule="R5", status="ambiguous_title_invalid_label",
                      reason=f"title prefix '{prefix}' but label "
                             f"'{invalidating[0]}' marks the report as invalid")
    elif prefix in TITLE_PREFIX_TYPES:
        reason = f"title prefix '{prefix}' declared by the reporter"
        if unconfirmed:
            reason += f"; label '{unconfirmed[0]}' (not confirmed by maintainers)"
        result.update(rule="R5", status="unambiguous_title_prefix",
                      proposed_type=TITLE_PREFIX_TYPES[prefix],
                      source="reporter title", reason=reason)
    elif prefix in AMBIGUOUS_PREFIXES:
        result.update(rule="R6", status="ambiguous_title_prefix",
                      reason=f"title prefix '{prefix}': " + AMBIGUOUS_PREFIXES[prefix])
    elif prefix and ERROR_PREFIX.search(prefix):
        result.update(rule="R6", status="ambiguous_title_prefix",
                      reason=f"title starts with an error name '{prefix}': "
                             "may be a Bug or a usage Question")
    else:
        if not labels:
            why = "no labels"
        else:
            why = "no type label"
        why += "; title prefix is not a type declaration" if prefix else "; no title prefix"
        result.update(rule="R7", status="unclassifiable", reason=why)

    result["group"] = GROUPS[result["status"]]
    return result


def variants(original_type, result):
    v0 = original_type
    v1 = result["proposed_type"] if result["rule"] == "R3" else v0
    title = result["rule"] == "R5" and result["status"] == "unambiguous_title_prefix"
    v2 = result["proposed_type"] if title else v1
    v3 = result["proposed_type"] if title and not result["unconfirmed_flag"] else v1
    return {"type_v0": v0, "type_v1": v1, "type_v2": v2, "type_v3": v3}


def url(issue):
    return f"https://github.com/{issue['repository']}/issues/{issue['issue_number']}"


def build(issues):
    rows = []
    for issue in issues:
        recomputed = classify_issue(issue["labels"])
        if recomputed != issue["issue_type"]:
            raise ValueError(f"issues.csv differs from classify_issues for {url(issue)}")

        result = evaluate(issue)
        row = {
            "repository": issue["repository"],
            "issue_number": issue["issue_number"],
            "url": url(issue),
            "title": issue["title"],
            "labels": issue["labels"],
            "original_type": issue["issue_type"],
            **{key: result[key] for key in (
                "rule", "status", "group", "proposed_type", "source",
                "reason", "unconfirmed_flag", "title_prefix", "title_prefix_type",
            )},
        }
        row.update(variants(issue["issue_type"], result))
        rows.append(row)
    return rows


def summary_rows(rows):
    out = []
    for status, count in Counter(row["status"] for row in rows).most_common():
        out.append({"table": "status", "variant": "", "key": status,
                    "group": GROUPS[status], "issues": count})
    for group, count in Counter(row["group"] for row in rows).most_common():
        out.append({"table": "group", "variant": "", "key": group,
                    "group": group, "issues": count})
    flagged = sum(row["unconfirmed_flag"] and row["status"] == "unambiguous_title_prefix"
                  for row in rows)
    out.append({"table": "title_rule", "variant": "", "key": "title_prefix_unconfirmed",
                "group": "unambiguous", "issues": flagged})
    for variant in ("type_v0", "type_v1", "type_v2", "type_v3"):
        for issue_type, count in sorted(Counter(row[variant] for row in rows).items()):
            out.append({"table": "variant_counts", "variant": variant, "key": issue_type,
                        "group": "", "issues": count})
    return out


def agreement_rows(rows):
    """Title rule applied to issues already classified by labels."""
    out = []
    for row in rows:
        if row["original_type"] == "Unknown":
            continue
        if row["title_prefix_type"] or row["title_prefix"] in AMBIGUOUS_PREFIXES:
            out.append({
                "url": row["url"],
                "title": row["title"],
                "labels": row["labels"],
                "label_type": row["original_type"],
                "title_prefix": row["title_prefix"],
                "title_prefix_type": row["title_prefix_type"] or "ambiguous",
                "agrees": row["title_prefix_type"] == row["original_type"],
            })
    return out


def stratum(row):
    if row["status"] == "unambiguous_label_original":
        return "S1_label_original"
    if row["status"] in ("unambiguous_label_new_rule", "unambiguous_title_prefix"):
        return "S2_new_rules"
    if row["group"] == "ambiguous":
        return "S3_ambiguous"
    return "S4_unclassifiable"


def manual_sample(rows):
    generator = random.Random(SEED)
    by_stratum = defaultdict(list)
    for row in rows:
        by_stratum[stratum(row)].append(row)

    sample = []
    for name in sorted(by_stratum):
        members = sorted(by_stratum[name],
                         key=lambda r: (r["repository"], int(r["issue_number"])))
        chosen = members if len(members) <= SAMPLE_PER_STRATUM else \
            generator.sample(members, SAMPLE_PER_STRATUM)
        chosen = sorted(chosen, key=lambda r: (r["repository"], int(r["issue_number"])))
        for row in chosen:
            sample.append({
                "sample_id": f"{name[:2]}-{len(sample) + 1:02d}",
                "stratum": name,
                "stratum_size": len(members),
                "url": row["url"],
                "title": row["title"],
                "labels": row["labels"],
                "automatic_status": row["status"],
                "automatic_type": row["proposed_type"] or "Unknown",
                "automatic_source": row["source"],
                "automatic_reason": row["reason"],
                "manual_type": "",
                "manual_confidence": "",
                "manual_notes": "",
                "verification_status": "unverified",
            })
    return sample


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def md(text):
    return str(text).replace("|", "\\|").replace("`", "'")


def report(rows, agreement, sample):
    generator = random.Random(SEED)
    lines = [
        "# Issue type classification: rules and examples",
        "",
        "Generated by `src/validate_issue_types.py` (seed "
        f"{SEED}). Do not edit by hand; rerun the script instead.",
        "",
        "**Nothing in this report has been manually verified.** Statuses and "
        "types are produced by rules. The manual review sample in "
        "`data/classification_manual_review_sample.csv` is unreviewed.",
        "",
        "## Rules",
        "",
        "| Rule | Condition | Result | Source |",
        "|---|---|---|---|",
        "| R1 | Existing label mapping gives one type | unambiguous | maintainer label |",
        "| R2 | Existing label mapping gives several types | ambiguous | - |",
        "| R3 | New explicit type label: "
        + ", ".join(f"`{k}` -> {v}" for k, v in NEW_LABEL_MAPPING.items())
        + " | unambiguous | maintainer label |",
        "| R4 | Ambiguous type label: "
        + ", ".join(f"`{k}`" for k in AMBIGUOUS_LABELS) + " | ambiguous | - |",
        "| R5 | Title prefix: "
        + ", ".join(f"`{k}` -> {v}" for k, v in TITLE_PREFIX_TYPES.items())
        + " | unambiguous, or ambiguous with a label "
        + ", ".join(f"`{k}`" for k in sorted(INVALIDATING_LABELS))
        + "; flagged with "
        + ", ".join(f"`{k}`" for k in sorted(UNCONFIRMED_LABELS))
        + " | reporter title |",
        "| R6 | Title prefix: "
        + ", ".join(f"`{k}`" for k in AMBIGUOUS_PREFIXES)
        + ", or an error name | ambiguous | - |",
        "| R7 | None of the above | unclassifiable | - |",
        "",
        "Prefixes are matched case-insensitively at the start of the title, as "
        "`[prefix]` or `prefix:`. A label always takes precedence over the title.",
        "",
        "## Counts",
        "",
        "| Status | Group | Issues |",
        "|---|---|---:|",
    ]
    for status, count in Counter(row["status"] for row in rows).most_common():
        lines.append(f"| {status} | {GROUPS[status]} | {count} |")

    lines += ["", "| Variant | " + " | ".join(
        ["Bug", "Documentation", "Enhancement", "Feature", "Question", "Unknown"]) + " |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for variant, label in [("type_v0", "V0 original"), ("type_v1", "V1 + R3"),
                           ("type_v2", "V2 + R3 + R5"),
                           ("type_v3", "V3 + R3 + R5 without unconfirmed")]:
        counts = Counter(row[variant] for row in rows)
        lines.append(f"| {label} | " + " | ".join(
            str(counts.get(t, 0)) for t in
            ["Bug", "Documentation", "Enhancement", "Feature", "Question", "Unknown"]) + " |")

    agree = sum(row["agrees"] for row in agreement if row["title_prefix_type"] != "ambiguous")
    typed = sum(row["title_prefix_type"] != "ambiguous" for row in agreement)
    lines += [
        "",
        "## Title rule on issues already classified by labels",
        "",
        f"Among the 115 label-classified issues, {typed} have an explicit type "
        f"prefix in the title; the prefix agrees with the label type in {agree} of "
        f"them. This is an automatic consistency check, not a manual validation.",
        "",
        "## Examples",
        "",
        "Examples are drawn at random with the fixed seed.",
    ]

    for status in GROUPS:
        members = sorted((r for r in rows if r["status"] == status),
                         key=lambda r: (r["repository"], int(r["issue_number"])))
        if not members:
            continue
        chosen = members if len(members) <= EXAMPLES_PER_STATUS else \
            generator.sample(members, EXAMPLES_PER_STATUS)
        lines += ["", f"### {status} ({GROUPS[status]}, {len(members)} issues)", ""]
        for row in sorted(chosen, key=lambda r: (r["repository"], int(r["issue_number"]))):
            assigned = row["proposed_type"] or "no type"
            lines.append(
                f"- [{row['repository']}#{row['issue_number']}]({row['url']}) "
                f"\"{md(row['title'])}\" | labels: {md(row['labels']) or 'none'} | "
                f"-> {assigned}; {md(row['reason'])}"
            )

    lines += [
        "",
        "## Manual review sample",
        "",
        f"{len(sample)} issues, at most {SAMPLE_PER_STRATUM} per stratum, drawn "
        f"with seed {SEED}:",
        "",
    ]
    for name, count in sorted(Counter(r["stratum"] for r in sample).items()):
        size = next(r["stratum_size"] for r in sample if r["stratum"] == name)
        lines.append(f"- {name}: {count} of {size} issues")
    lines += [
        "",
        "Instructions for the reviewer: open each URL, read the issue and its "
        "discussion, and fill in `manual_type` (Bug, Feature, Enhancement, "
        "Documentation, Question, or None), `manual_confidence` (high, medium, "
        "low) and `manual_notes`. Change `verification_status` to `verified` "
        "only after the review. Use a copy of the file, so that the generated "
        "sample stays unchanged.",
        "",
    ]
    return "\n".join(lines)


def main():
    with (DATA / "issues.csv").open("r", newline="", encoding="utf-8") as file:
        issues = list(csv.DictReader(file))

    rows = build(issues)
    agreement = agreement_rows(rows)
    sample = manual_sample(rows)

    write_csv(DATA / "classification_validation_issues.csv", rows)
    write_csv(DATA / "classification_validation_summary.csv", summary_rows(rows))
    write_csv(DATA / "classification_title_rule_agreement.csv", agreement)
    write_csv(DATA / "classification_manual_review_sample.csv", sample)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "classification_validation_examples.md").write_text(
        report(rows, agreement, sample), encoding="utf-8", newline="\n")

    print("Statuses:")
    for status, count in Counter(row["status"] for row in rows).most_common():
        print(f"  {count:3} {status}")
    print("\nVariant counts:")
    for variant in ("type_v0", "type_v1", "type_v2", "type_v3"):
        print(f"  {variant}: {dict(sorted(Counter(r[variant] for r in rows).items()))}")
    print("\nNew R5 classifications by repository and type:")
    print("  ", Counter((r["repository"], r["proposed_type"], r["unconfirmed_flag"])
                       for r in rows if r["status"] == "unambiguous_title_prefix"))
    print("\nTitle rule vs labels:", Counter(
        (r["label_type"], r["title_prefix_type"], r["agrees"]) for r in agreement))
    print("\nSample:", Counter(r["stratum"] for r in sample))
    print("\nAmbiguous and new-rule issues:")
    for row in rows:
        if row["group"] == "ambiguous" or row["rule"] == "R3":
            print(f"  {row['status']:32} {row['repository']}#{row['issue_number']} "
                  f"| {row['title'][:55]} | {row['reason'][:70]}")


if __name__ == "__main__":
    main()
