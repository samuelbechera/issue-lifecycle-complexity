"""
Build the workbook for the manual validation of issue types.

The workbook presents the existing stratified sample of 60 issues
(data/classification_manual_review_sample.csv, seed 20261109, created by
src/validate_issue_types.py) for review by a person. The script does not
classify anything itself and decides no ambiguous case: proposed types are
copied from the existing rule-based results, and for ambiguous issues and
unconfirmed bug reports the proposed type is left as "Not decided".

Reads (read-only):
  data/classification_manual_review_sample.csv
  data/classification_validation_issues.csv
Writes (new file only):
  data/classification_manual_review.xlsx

The workbook is meant to be filled in by hand. To avoid destroying a review in
progress, the script refuses to overwrite an existing workbook unless it is
run with --force.

Run from the project root:
  .venv/Scripts/python.exe src/build_manual_review_workbook.py
"""

import sys

# Keep src/ free of __pycache__ when the project modules are imported.
sys.dont_write_bytecode = True

import csv
import datetime
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from classify_issues import LABEL_MAPPING
from validate_issue_types import (
    AMBIGUOUS_LABELS,
    AMBIGUOUS_PREFIXES,
    INVALIDATING_LABELS,
    NEW_LABEL_MAPPING,
    SEED,
    TITLE_PREFIX_TYPES,
    UNCONFIRMED_LABELS,
)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = DATA / "classification_manual_review.xlsx"

TYPES = ["Bug", "Feature", "Enhancement", "Documentation", "Question", "Unknown"]
CONFIDENCE = ["High", "Medium", "Low"]
UNKNOWN_REASONS = ["None of the five types", "Insufficient information"]
STATUSES = ["unverified", "verified"]
NOT_DECIDED = "Not decided"

FONT = "Arial"
INPUT_FILL = PatternFill("solid", start_color="FFFF00")
HEADER_FILL = PatternFill("solid", start_color="D9E1F2")
AUTO_HEADER_FILL = PatternFill("solid", start_color="EDEDED")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")

# Fixed document dates keep the workbook content reproducible.
FIXED_TIME = datetime.datetime(2026, 11, 9)


def read_csv(name):
    with (DATA / name).open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def describe(sample_row, issue):
    """Proposed type, title suggestion and review flag, without new decisions."""
    status = issue["status"]
    unconfirmed = issue["unconfirmed_flag"] == "True"
    suggestion = issue["title_prefix_type"]

    if status == "unambiguous_label_original":
        proposed, source = issue["proposed_type"], "Maintainer label (original rule)"
        flag = ("Maintainer label gives the type, but the issue is also labeled "
                "as unconfirmed" if unconfirmed else "")
    elif status == "unambiguous_label_new_rule":
        proposed, source = issue["proposed_type"], "Maintainer label (new rule)"
        flag = "New label rule, not part of the original classification"
    elif status == "unambiguous_title_prefix" and unconfirmed:
        proposed, source = NOT_DECIDED, "Reporter title"
        flag = "Unconfirmed report: the title declares a type, maintainers did not confirm it"
    elif status == "unambiguous_title_prefix":
        proposed, source = issue["proposed_type"], "Reporter title"
        flag = "Type declared by the reporter in the title, not by a maintainer"
    elif issue["group"] == "ambiguous":
        proposed, source = NOT_DECIDED, "None"
        flag = "Ambiguous: " + issue["reason"]
    else:
        proposed, source = "Unknown (no evidence)", "None"
        flag = "No type evidence in labels or title"

    return {
        "original_type": issue["original_type"],
        "proposed_type": proposed,
        "title_prefix_suggestion": suggestion or "",
        "type_source": source,
        "review_flag": flag,
        "reasoning": issue["reason"],
        "automatic_status": status,
        "stratum": sample_row["stratum"],
        "stratum_size": int(sample_row["stratum_size"]),
    }


def style_header(cell, fill=HEADER_FILL):
    cell.font = Font(name=FONT, bold=True)
    cell.fill = fill
    cell.alignment = WRAP
    cell.border = BORDER


def write_text_sheet(sheet, blocks, widths):
    """blocks: list of (kind, values) with kind in title/heading/text/table."""
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width
    row = 1
    for kind, values in blocks:
        if kind == "title":
            sheet.cell(row, 1, values).font = Font(name=FONT, bold=True, size=14)
            row += 2
        elif kind == "heading":
            sheet.cell(row, 1, values).font = Font(name=FONT, bold=True, size=11)
            row += 1
        elif kind == "text":
            cell = sheet.cell(row, 1, values)
            cell.font = Font(name=FONT)
            cell.alignment = WRAP
            sheet.merge_cells(start_row=row, start_column=1, end_row=row,
                              end_column=len(widths))
            sheet.row_dimensions[row].height = max(15, 15 * (len(values) // 130 + 1))
            row += 1
        elif kind == "table":
            header, *body = values
            for column, value in enumerate(header, start=1):
                style_header(sheet.cell(row, column, value))
            row += 1
            for line in body:
                for column, value in enumerate(line, start=1):
                    cell = sheet.cell(row, column, value)
                    cell.font = Font(name=FONT)
                    cell.alignment = WRAP
                    cell.border = BORDER
                row += 1
        elif kind == "space":
            row += 1
    return row


def instructions_sheet(workbook):
    sheet = workbook.active
    sheet.title = "Instructions"
    blocks = [
        ("title", "Manual validation of issue types"),
        ("text", "This workbook contains the 60 issues of the stratified random sample "
                 f"(seed {SEED}) created by src/validate_issue_types.py. It is a "
                 "review form: nothing in it has been manually verified yet. The "
                 "automatic columns come from rules, not from a reviewer."),
        ("space", None),
        ("heading", "Legend"),
        ("table", [
            ["Cell style", "Meaning"],
            ["Yellow cells (sheet Review)", "Fill these in. They are the only cells to edit."],
            ["Grey headers (sheet Review)", "Automatic information. Do not edit."],
        ]),
        ("space", None),
        ("heading", "Steps"),
        ("table", [
            ["Step", "What to do"],
            ["1", "Read the sheet Type rules once, especially the definitions and the "
                  "difference between a maintainer label and a title prefix."],
            ["2", "In the sheet Review, keep the grey column group (Automatic "
                  "classification) collapsed, so that the proposed type does not "
                  "influence your decision."],
            ["3", "For each row, open the link and read the issue text, the "
                  "discussion and the labels. Do not decide from the title alone."],
            ["4", "Choose manual_issue_type from the list. Use Unknown if the issue "
                  "belongs to none of the five types or if the information is "
                  "insufficient, and then choose unknown_reason."],
            ["5", "Choose confidence: High (the issue clearly fits one type), Medium "
                  "(fits best, but another type is plausible), Low (a guess)."],
            ["6", "In review_notes, give the evidence in one or two sentences, for "
                  "example what the maintainers said. Always add a note when "
                  "confidence is not High."],
            ["7", "Fill in reviewer and review_date, and set verification_status to "
                  "verified only after the row is complete."],
            ["8", "Only after deciding, expand the grey group if you want to compare "
                  "your decision with the automatic one. Do not change a decision to "
                  "match the automatic type."],
        ]),
        ("space", None),
        ("heading", "Rules for the reviewer"),
        ("text", "Judge each issue independently by its content. For ambiguous cases "
                 "(proposed type 'Not decided'), including type: proposal and "
                 "unconfirmed bug reports, no answer is expected in advance: decide "
                 "from the issue, or choose Unknown with a reason."),
        ("text", "Do not edit the generated file name in place if it may be "
                 "regenerated; save the reviewed workbook under a new name, for "
                 "example classification_manual_review_<reviewer>.xlsx."),
        ("text", "If two people review the sample, each should work on a separate "
                 "copy without seeing the other's answers, so that their agreement "
                 "can be measured."),
        ("space", None),
        ("heading", "Format example (fictitious, not one of the 60 issues)"),
        ("table", [
            ["manual_issue_type", "unknown_reason", "confidence", "review_notes",
             "reviewer", "review_date", "verification_status"],
            ["Bug", "", "High", "Crash reproduced by a maintainer in a comment; fixed "
             "by a linked pull request.", "SB", "2026-11-12", "verified"],
        ]),
    ]
    write_text_sheet(sheet, blocks, [28, 28, 14, 46, 12, 14, 20])
    sheet.sheet_view.showGridLines = False


def rules_sheet(workbook):
    sheet = workbook.create_sheet("Type rules")

    def labels_for(issue_type):
        names = [k for k, v in LABEL_MAPPING.items() if v == issue_type]
        names += [f"{k} (new rule)" for k, v in NEW_LABEL_MAPPING.items() if v == issue_type]
        return ", ".join(names) or "-"

    def prefixes_for(issue_type):
        return ", ".join(k for k, v in TITLE_PREFIX_TYPES.items() if v == issue_type) or "-"

    definitions = {
        "Bug": ("The issue reports behavior that differs from the intended or "
                "documented behavior: a defect, crash, wrong result or regression.",
                "A crash caused by wrong usage is a Question. A report that maintainers "
                "dismissed as not a bug is not a Bug. A report that was never confirmed "
                "is a Bug only if the issue itself shows a defect; otherwise Unknown "
                "with 'Insufficient information'."),
        "Feature": ("The issue asks for a new capability that does not exist yet.",
                    "Feature adds something new (for example a new option or API); "
                    "Enhancement improves something that exists."),
        "Enhancement": ("The issue asks to improve existing functionality, for example "
                        "its performance, usability or API ergonomics, without adding a "
                        "new capability.",
                        "type: proposal and 'Proposal:' titles belong here or under "
                        "Feature; decide from the content, and use Low confidence and a "
                        "note if both fit."),
        "Documentation": ("The issue concerns documentation that is missing, wrong or "
                          "unclear.",
                          "A defect that is visible only in the docs build is still "
                          "Documentation; a code defect described in the docs is a Bug."),
        "Question": ("The issue asks for help, usage advice or clarification, without "
                     "reporting a defect or requesting a change.",
                     "If the answer turns out to be 'this is a bug', classify as Bug."),
        "Unknown": ("None of the five types applies (for example release tasks, CI, "
                    "refactoring, spam, general discussion), or the available "
                    "information does not allow a decision.",
                    "Always choose unknown_reason, so that 'not a type' and 'cannot "
                    "decide' can be told apart."),
    }

    rule_rows = [
        ["R1", "The existing label mapping gives exactly one type",
         "Type from maintainer label (original classification)"],
        ["R2", "The existing label mapping gives several types", "Ambiguous: not decided"],
        ["R3", "New explicit type label: "
         + ", ".join(f"{k} -> {v}" for k, v in NEW_LABEL_MAPPING.items()),
         "Type from maintainer label (new rule, experimental)"],
        ["R4", "Ambiguous type label: " + ", ".join(AMBIGUOUS_LABELS),
         "Ambiguous: not decided"],
        ["R5", "The title starts with an explicit type prefix written as [prefix] or "
               "prefix:", "Type declared by the reporter (experimental). Not decided if "
               "the issue is labeled " + ", ".join(sorted(UNCONFIRMED_LABELS))
         + "; ambiguous if labeled " + ", ".join(sorted(INVALIDATING_LABELS))],
        ["R6", "The title starts with " + ", ".join(AMBIGUOUS_PREFIXES)
         + ", or an error name such as TypeError:", "Ambiguous: not decided"],
        ["R7", "None of the above", "Unknown: no evidence"],
    ]

    blocks = [
        ("title", "Issue types and classification rules"),
        ("heading", "Definitions for the reviewer"),
        ("table", [["Type", "Definition", "Borderline cases",
                    "Maintainer labels mapped automatically", "Title prefixes (reporter)"]]
         + [[t, definitions[t][0], definitions[t][1], labels_for(t), prefixes_for(t)]
            for t in TYPES]),
        ("space", None),
        ("heading", "Maintainer label versus title prefix"),
        ("text", "A maintainer label (for example 'Type: Bug') is assigned by the "
                 "project's maintainers or their automation after reading the issue. "
                 "It is the source of the original classification used in the article "
                 "(rule R1)."),
        ("text", "A title prefix (for example 'Bug:') is written by the person who "
                 "reported the issue, often because an issue template suggests it. It "
                 "states what the reporter believes, not what the maintainers "
                 "confirmed. A report titled 'Bug:' may turn out to be a usage question, "
                 "a duplicate, or not reproducible."),
        ("text", "Title-based types are therefore weaker evidence and are used only in "
                 "the experimental variants. The review should establish how often each "
                 "source matches the content of the issue."),
        ("space", None),
        ("heading", "Automatic rules (applied in this order; the first match wins)"),
        ("table", [["Rule", "Condition", "Result"]] + rule_rows),
        ("space", None),
        ("text", "Prefixes are matched case-insensitively at the start of the title. A "
                 "label always takes precedence over the title. Issue bodies and "
                 "discussions were not collected, so no rule uses them."),
    ]
    write_text_sheet(sheet, blocks, [16, 46, 46, 34, 30])
    sheet.sheet_view.showGridLines = False


def review_sheet(workbook, rows):
    sheet = workbook.create_sheet("Review")
    identity = [("review_order", 8), ("sample_id", 9), ("repository", 18),
                ("issue_number", 9), ("link", 12), ("title", 48), ("labels", 26)]
    inputs = [("manual_issue_type", 16), ("unknown_reason", 22), ("confidence", 11),
              ("review_notes", 42), ("reviewer", 11), ("review_date", 12),
              ("verification_status", 14)]
    automatic = [("original_type", 12), ("proposed_type", 16),
                 ("title_prefix_suggestion", 13), ("type_source", 22),
                 ("review_flag", 38), ("reasoning", 38), ("automatic_status", 24),
                 ("stratum", 18), ("stratum_size", 9)]
    columns = identity + inputs + automatic

    for index, (name, width) in enumerate(columns, start=1):
        fill = AUTO_HEADER_FILL if index > len(identity) + len(inputs) else HEADER_FILL
        style_header(sheet.cell(1, index, name), fill)
        sheet.column_dimensions[get_column_letter(index)].width = width

    first_input = len(identity) + 1
    first_auto = len(identity) + len(inputs) + 1

    for position, row in enumerate(rows, start=2):
        values = [position - 1, row["sample_id"], row["repository"],
                  int(row["issue_number"]), "open issue", row["title"], row["labels"]]
        values += ["", "", "", "", "", "", "unverified"]
        values += [row[name] for name, _ in automatic]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(position, column, value)
            cell.font = Font(name=FONT)
            cell.alignment = WRAP
            cell.border = BORDER
            if first_input <= column < first_auto:
                cell.fill = INPUT_FILL
        link = sheet.cell(position, 5)
        link.hyperlink = row["url"]
        link.font = Font(name=FONT, color="0563C1", underline="single")

    last = len(rows) + 1

    def validation(options, column, prompt):
        rule = DataValidation(type="list", formula1='"' + ",".join(options) + '"',
                              allow_blank=True, showErrorMessage=True,
                              errorTitle="Invalid value",
                              error="Choose a value from the list.",
                              promptTitle=columns[column - 1][0], prompt=prompt)
        rule.showInputMessage = True
        letter = get_column_letter(column)
        rule.add(f"{letter}2:{letter}{last}")
        sheet.add_data_validation(rule)

    validation(TYPES, first_input, "Type decided from the issue content.")
    validation(UNKNOWN_REASONS, first_input + 1, "Only when manual_issue_type is Unknown.")
    validation(CONFIDENCE, first_input + 2, "High, Medium or Low.")
    validation(STATUSES, first_input + 6, "Set to verified only after review.")

    date = DataValidation(type="date", operator="greaterThan", formula1="46000",
                          allow_blank=True, showErrorMessage=True,
                          error="Enter a date, for example 2026-11-12.")
    letter = get_column_letter(first_input + 5)
    date.add(f"{letter}2:{letter}{last}")
    sheet.add_data_validation(date)
    for position in range(2, last + 1):
        sheet.cell(position, first_input + 5).number_format = "yyyy-mm-dd"

    # Automatic columns grouped and collapsed, so the review can be blind.
    sheet.column_dimensions.group(get_column_letter(first_auto),
                                  get_column_letter(len(columns)),
                                  outline_level=1, hidden=True)
    sheet.sheet_properties.outlinePr.summaryRight = False
    sheet.freeze_panes = "H2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{last}"
    return first_input, first_auto, last


def summary_sheet(workbook, first_input, first_auto, last):
    sheet = workbook.create_sheet("Summary")
    manual = f"Review!${get_column_letter(first_input)}$2:${get_column_letter(first_input)}${last}"
    status = f"Review!${get_column_letter(first_input + 6)}$2:${get_column_letter(first_input + 6)}${last}"
    proposed = f"Review!${get_column_letter(first_auto + 1)}$2:${get_column_letter(first_auto + 1)}${last}"
    source = f"Review!${get_column_letter(first_auto + 3)}$2:${get_column_letter(first_auto + 3)}${last}"

    rows = [
        ("Progress", None),
        ("Issues in the sample", f"=COUNTA(Review!$B$2:$B${last})"),
        ("Rows with manual_issue_type", f"=COUNTA({manual})"),
        ("Rows marked verified", f'=COUNTIF({status},"verified")'),
        ("Manual types (verified rows only)", None),
    ]
    rows += [(t, f'=COUNTIFS({manual},"{t}",{status},"verified")') for t in TYPES]
    rows += [("Agreement of manual type with proposed type (verified rows only)", None)]
    for label, value in [("Maintainer label (original rule)", "Maintainer label (original rule)"),
                         ("Maintainer label (new rule)", "Maintainer label (new rule)"),
                         ("Reporter title", "Reporter title")]:
        rows += [
            (f"{label}: verified rows with a proposed type",
             f'=SUMPRODUCT(({source}="{value}")*({status}="verified")*({proposed}<>"{NOT_DECIDED}"))'),
            (f"{label}: of which manual type equals proposed type",
             f'=SUMPRODUCT(({source}="{value}")*({status}="verified")*({manual}={proposed}))'),
        ]

    sheet.column_dimensions["A"].width = 62
    sheet.column_dimensions["B"].width = 12
    for index, (label, formula) in enumerate(rows, start=1):
        cell = sheet.cell(index, 1, label)
        cell.font = Font(name=FONT, bold=formula is None)
        if formula:
            value = sheet.cell(index, 2, formula)
            value.font = Font(name=FONT)
    note = len(rows) + 2
    sheet.cell(note, 1, "All values are formulas over the sheet Review and update "
                        "when it is filled in. Agreement counts are descriptive; with 15 "
                        "issues per stratum they are not precise estimates.").font = Font(
        name=FONT, italic=True)
    sheet.cell(note, 1).alignment = WRAP
    sheet.row_dimensions[note].height = 45


def main():
    force = "--force" in sys.argv[1:]
    if OUTPUT.exists() and not force:
        sys.exit(f"{OUTPUT.relative_to(ROOT)} already exists and may contain a review. "
                 "Not overwritten; rerun with --force to replace it.")

    sample = read_csv("classification_manual_review_sample.csv")
    issues = {row["url"]: row for row in read_csv("classification_validation_issues.csv")}

    if len(sample) != 60 or any(row["verification_status"] != "unverified" for row in sample):
        raise ValueError("Unexpected sample: expected 60 unverified rows.")

    rows = []
    for sample_row in sample:
        issue = issues[sample_row["url"]]
        rows.append({
            "sample_id": sample_row["sample_id"],
            "repository": issue["repository"],
            "issue_number": issue["issue_number"],
            "url": sample_row["url"],
            "title": issue["title"],
            "labels": issue["labels"],
            **describe(sample_row, issue),
        })

    # Present the rows in a random order (fixed seed), so that the reviewer does
    # not see the strata as blocks. The sample itself is unchanged.
    random.Random(SEED).shuffle(rows)

    workbook = Workbook()
    workbook.properties.creator = "src/build_manual_review_workbook.py"
    workbook.properties.created = FIXED_TIME
    workbook.properties.modified = FIXED_TIME
    instructions_sheet(workbook)
    rules_sheet(workbook)
    first_input, first_auto, last = review_sheet(workbook, rows)
    summary_sheet(workbook, first_input, first_auto, last)
    workbook.calculation.fullCalcOnLoad = True
    workbook.save(OUTPUT)

    print(f"Saved {OUTPUT.relative_to(ROOT)} with {len(rows)} issues.")
    print("Proposed types:", {k: sum(r["proposed_type"] == k for r in rows)
                              for k in sorted({r["proposed_type"] for r in rows})})


if __name__ == "__main__":
    main()
