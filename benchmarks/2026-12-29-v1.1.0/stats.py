"""One-sided exact sign test over the pass/fail pairs. Usage: python3 stats.py [scores.jsonl]"""

import json
import sys
from math import comb
from pathlib import Path

source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("scores.jsonl")
rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
passed = {(r["arm"], r["task"]): r["pass"] for r in rows}
tasks = {arm: sorted(t for a, t in passed if a == arm) for arm in ("base", "type-o")}
assert tasks["base"] == tasks["type-o"], "the arms don't have the same tasks"

pairs = [(passed["base", t], passed["type-o", t]) for t in tasks["base"]]
for area in dict.fromkeys(t.rpartition("-")[0] for t in tasks["base"]):
    here = [t for t in tasks["base"] if t.startswith(area)]
    print(area, *(f"{arm} {sum(passed[arm, t] for t in here)}/{len(here)}" for arm in tasks))
wins, losses = pairs.count((False, True)), pairs.count((True, False))
n = wins + losses
p = sum(comb(n, k) for k in range(wins, n + 1)) / 2**n
print(f"both {pairs.count((True, True))}, only type-o {wins}, only base {losses}, neither {pairs.count((False, False))}")
print(f"one-sided p = {p:.4f}")
