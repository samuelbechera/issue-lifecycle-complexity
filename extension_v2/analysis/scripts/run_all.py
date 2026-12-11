"""Run the complete v2 analysis in order and write a manifest.

Usage (project root):
  extension_v2\\.venv-analysis\\Scripts\\python.exe -X utf8 extension_v2\\analysis\\scripts\\run_all.py
Writes results/analysis_manifest.json (environment, seed, input and output SHA-256).
"""
from __future__ import annotations

import datetime as dt
import runpy
import sys
import time
from pathlib import Path

import common as c

STEPS = ["a00_validate_v1_rule", "a01_data_audit", "a02_build_metrics", "a03_rq1", "a04_rq2",
         "a05_rq3", "a06_supplementary", "a07_v1_v2", "a08_figures", "a09_rq2_automated_validation",
         "a11_crossref_agreement"]


def main():
    here = Path(__file__).resolve().parent
    manifest = {"started_at": dt.datetime.now(dt.timezone.utc).isoformat(), "environment": c.environment(),
                "inputs": {p.name: c.sha256(p) for p in sorted(c.PROC.glob("*.csv"))}, "steps": []}
    for step in STEPS:
        t0 = time.time()
        print(f"\n=== {step}", flush=True)
        sys.argv = [str(here / f"{step}.py")]
        try:
            runpy.run_path(str(here / f"{step}.py"), run_name="__main__")
        except SystemExit as e:                       # a step that ends with sys.exit(0) must not stop the run
            if e.code not in (0, None):
                raise
        manifest["steps"].append({"step": step, "seconds": round(time.time() - t0, 1)})
    outputs = {}
    roots = [c.RESULTS / d for d in ("audit", "metrics", "rq1", "rq2", "rq3", "supplementary", "v1_v2", "rq2_validation", "crossref_check")] + \
            [c.FIGURES / d for d in ("rq1", "rq2", "rq3", "supplementary", "rq2_validation")]
    for root in roots:
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix != ".pdf":          # PDF files embed a creation date
                outputs[str(p.relative_to(c.EXT)).replace("\\", "/")] = c.sha256(p)
    manifest["outputs"] = outputs
    manifest["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    c.write_json(c.RESULTS / "analysis_manifest.json", manifest)
    c.check_inputs()
    print(f"\nmanifest: {len(outputs)} output files; originals and inputs unchanged")


if __name__ == "__main__":
    main()
