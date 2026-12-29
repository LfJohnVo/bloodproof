"""Turn the raw command results into the one JSON line that score.sh prints."""
import json
import os
import sys

task, hidden_dir, check_code, test_code, extra, extra_why, test_json, check_txt, test_err = sys.argv[1:]

hidden_files = {
    os.path.relpath(os.path.join(root, name), hidden_dir)
    for root, _, names in os.walk(hidden_dir)
    for name in names
    if name.endswith("_tests.blood")
}


def tail(path, size=400):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()[:size].strip()


report = None
with open(test_json, encoding="utf-8", errors="replace") as handle:
    for line in handle:
        line = line.strip()
        if line.startswith("{"):
            try:
                candidate = json.loads(line)
            except ValueError:
                continue
            if "choices" in candidate:
                report = candidate

tests = {"hidden": 0, "hidden_passed": 0, "visible": 0, "visible_passed": 0, "refused": 0}
failed = []
seen = set()
if report:
    tests["refused"] = report.get("refused", 0) + len(report.get("refusals", []))
    for choice in report["choices"]:
        kind = "hidden" if choice["path"] in hidden_files else "visible"
        seen.add(choice["path"])
        tests[kind] += 1
        stop = (choice.get("observation") or {}).get("stop")
        if stop == "Complete" and not choice.get("refusal"):
            tests[kind + "_passed"] += 1
        else:
            failed.append(choice["name"])

check_ok = check_code == "0"
tests_ok = (
    test_code == "0"
    and report is not None
    and report.get("ok") is True
    and report.get("failed", 1) == 0
    and tests["refused"] == 0
    and tests["hidden"] > 0
    and hidden_files <= seen
    and not failed
)
why = ""
if not check_ok:
    why = "check: " + ("timeout" if check_code == "124" else tail(check_txt))
elif report is None:
    why = "tests: " + ("timeout" if test_code == "124" else "no report: " + tail(test_err))
elif not tests_ok:
    why = "tests failed: " + ", ".join(failed[:6])
if extra != "true":
    why = (why + " | " if why else "") + "extra: " + extra_why.strip()[:300]

print(json.dumps({
    "task": task,
    "check": check_ok,
    "tests": tests,
    "extra": extra == "true",
    "pass": check_ok and tests_ok and extra == "true",
    "why": why,
}))
