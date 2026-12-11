"""
Pilot evaluation of the per-issue detail request (author decision 3, 2026-11-12).

Re-runs the cohort Search queries for the repositories of a dataset,
minimises the Search items with the same function as the issue objects
(v2_common.minimize_issue) and compares them field by field with the stored
detail records of the sampled issues.

Writes only aggregated results (no item data are stored):
  results/validation/<dataset>/search_vs_detail_fields.csv
      field, compared, equal, differ, only_in_detail, example_numbers
  results/validation/<dataset>/search_vs_detail_summary.json

Usage: python extension_v2/src/compare_search_vs_detail_v2.py --dataset pilot
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402
from collect_issues_v2 import month_slices, search_slice  # noqa: E402

SKIP = {"api_keys", "updated_at"}   # updated_at legitimately moves between the two retrievals


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", required=True)
    args = p.parse_args(argv)
    c.require_originals_unchanged()
    cfg = c.load_config()
    raw = c.raw_dir(args.dataset)
    out = c.guarded(c.EXT_ROOT / "results" / "validation" / args.dataset)
    run_id = "compare_" + c.new_run("compare", args.dataset, {})["run_id"]
    client = c.GitHubClient(cfg, run_id, raw / "request_log" / f"{run_id}.jsonl")
    pz = c.Pseudonymizer(cfg)

    stats, summary = {}, {"started_at": c.utc_now(), "repositories": {}}
    for meta_path in sorted((raw / "repositories").glob("*.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        s = meta_path.stem
        sample = json.loads((raw / "samples" / f"{s}.json").read_text(encoding="utf-8"))
        wanted = set(sample["numbers"])
        details = {r["number"]: r for r in c.jsonl_read(raw / "issues" / f"{s}.jsonl") if r.get("status") == 200}
        items = []
        start, end = c.parse_ts(cfg["cohort_start_utc"]), c.parse_ts(cfg["cohort_end_utc"])
        for a, b in month_slices(start, end):
            items.extend(search_slice(client, meta["full_name"], a, b, cfg["per_page"],
                                      cfg["search_max_results_per_query"], []))
        found = {it["number"]: c.minimize_issue(it, pz) for it in items if it["number"] in wanted}
        summary["repositories"][meta["full_name"]] = {"sampled": len(wanted), "found_in_search": len(found),
                                                       "missing_in_search": sorted(wanted - set(found))}
        for n, srec in found.items():
            d = (details.get(n) or {}).get("issue")
            if not d:
                continue
            for field in d:
                if field in SKIP:
                    continue
                st = stats.setdefault(field, {"compared": 0, "equal": 0, "differ": 0, "only_in_detail": 0, "examples": []})
                st["compared"] += 1
                if field not in srec or (srec[field] is None and d[field] is not None and field in ("closed_by",)):
                    st["only_in_detail"] += 1
                elif srec[field] == d[field]:
                    st["equal"] += 1
                else:
                    st["differ"] += 1
                    if len(st["examples"]) < 5:
                        st["examples"].append(f"{meta['full_name']}#{n}")
        keys_search = sorted({k for it in items for k in it.keys()})
        summary["repositories"][meta["full_name"]]["search_item_keys"] = keys_search
    summary["finished_at"] = c.utc_now()
    summary["requests"] = client.stats["requests"]
    out.mkdir(parents=True, exist_ok=True)
    with (out / "search_vs_detail_fields.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["field", "compared", "equal", "differ", "only_in_detail", "example_issues"])
        for field, st in sorted(stats.items()):
            w.writerow([field, st["compared"], st["equal"], st["differ"], st["only_in_detail"], ";".join(st["examples"])])
    (out / "search_vs_detail_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for field, st in sorted(stats.items()):
        flag = "" if st["equal"] == st["compared"] else "  <--"
        print(f"{field:22s} equal {st['equal']:3d}/{st['compared']:3d}  differ {st['differ']:3d}  only_in_detail {st['only_in_detail']:3d}{flag}")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'search_item_keys'} for k, v in summary["repositories"].items()}))
    c.require_originals_unchanged()


if __name__ == "__main__":
    main()
