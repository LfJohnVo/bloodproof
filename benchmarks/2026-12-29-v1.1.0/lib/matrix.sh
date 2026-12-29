#!/usr/bin/env bash
# matrix.sh [jobs]: score start, reference and broken of every task, inside the container.
# Prints one JSON line each with the variant and the seconds it took, and the counts at the end.
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export here
one() {
    t0=$(date +%s%N)
    line=$("$here/lib/dev.sh" "$1" "$2")
    echo "$line" | python3 -I -c '
import json, sys
r = json.loads(sys.stdin.readline())
print(json.dumps({"variant": sys.argv[1], "seconds": round(int(sys.argv[2]) / 1e9, 1), **r}))' "$2" "$(($(date +%s%N) - t0))"
}
export -f one
out=$(mktemp)
for t in $(ls "$here/tasks" | sort -V); do for v in start reference broken; do echo "$t $v"; done; done |
    xargs -P "${1:-6}" -L 1 bash -c 'one "$0" "$1"' >"$out"
python3 -I - "$out" <<'PY'
import json, sys
rows = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")]
order = ["start", "reference", "broken"]
rows.sort(key=lambda r: (r["task"], order.index(r["variant"])))
for r in rows:
    print(json.dumps(r))
want = {"start": False, "reference": True, "broken": False}
good = {v: sum(r["pass"] is want[v] for r in rows if r["variant"] == v) for v in want}
wrong = [r["task"] + " " + r["variant"] for r in rows if r["pass"] is not want[r["variant"]]]
print("# tasks: %d, scored: %d" % (len({r["task"] for r in rows}), len(rows)))
print("# start fails: %(start)d, start+reference passes: %(reference)d, start+broken fails: %(broken)d" % good)
print("# not as expected: " + (", ".join(wrong) or "none"))
secs = sorted(r["seconds"] for r in rows)
print("# seconds for one score: median %.1f, longest %.1f" % (secs[len(secs) // 2], secs[-1]))
PY
rm -f "$out"
