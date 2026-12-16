#!/usr/bin/env python3
"""Repeats the counts in the article from data/jobs.csv (one row per job of the run, standard library only).
minutes and tool_calls add up every run of a job: 11 jobs needed a second run after the first one ended.

  python3 scripts/stats.py [data/jobs.csv]
"""
import csv
import re
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "jobs.csv"
rows = list(csv.DictReader(path.open()))
merged = [r for r in rows if r["status"] == "merged"]
skipped = [r for r in rows if r["status"] == "skipped"]
qwen = [r for r in merged if r["finished_on"] == "Qwen/Qwen4-Max"]
glm = [r for r in merged if r["finished_on"] == "zai-org/GLM-5.4"]
mins = [float(r["minutes"]) for r in merged if r["minutes"]]
tools = [int(r["tool_calls"]) for r in merged if r["tool_calls"]]
revisions = [r for r in rows if re.search(r"_R\d+$", r["job"])]
t0 = min(datetime.strptime(r["started_at"], "%Y-%m-%dT%H:%M:%SZ") for r in rows if r["started_at"])
t1 = max(datetime.strptime(r["merged_at"], "%Y-%m-%dT%H:%M:%SZ") for r in merged)
wall = t1 - t0

print(f"jobs: {len(rows)} ({len(merged)} merged, {len(skipped)} skipped, {len(revisions)} of them revision jobs)")
print(f"finished on Qwen4-Max: {len(qwen)}   finished on GLM-5.4: {len(glm)}   fallback events: {sum(int(r['fallbacks']) for r in rows)}")
print(f"minutes per job (all its runs): median {statistics.median(mins):.1f}, mean {statistics.mean(mins):.1f}, p90 {sorted(mins)[int(len(mins) * 0.9)]:.1f}, max {max(mins):.1f}")
print(f"tool calls per job (all its runs): median {statistics.median(tools):.0f}, mean {statistics.mean(tools):.1f}, max {max(tools)}")
print(f"wall clock: {t0:%Y-%m-%d %H:%M}Z to {t1:%Y-%m-%d %H:%M}Z = {wall.seconds // 3600} h {wall.seconds % 3600 // 60} min")
