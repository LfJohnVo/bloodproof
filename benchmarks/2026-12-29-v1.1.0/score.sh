#!/usr/bin/env bash
# usage: score.sh <package-dir> <task-id>
# Prints one JSON line: {"task", "check", "tests", "pass", ...}. Works on a copy of the package.
set -u
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
src=${1:?usage: score.sh <package-dir> <task-id>}
task=${2:?usage: score.sh <package-dir> <task-id>}
tdir=$here/tasks/$task
[ -d "$tdir/hidden" ] || { echo "score.sh: unknown task $task" >&2; exit 2; }
[ -f "$src/package.blood" ] || { echo "score.sh: no package.blood in $src" >&2; exit 2; }

limit=${SCORE_TIMEOUT:-120}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -r "$src/." "$work/pkg"
unset BLOOD_TOOLCHAIN BLOOD_JOBS BLOOD_ENGINE
export BLOOD_NO_VERDICT_CACHE=1 NO_COLOR=1

# Extra conditions look at the package as delivered, before the hidden tests are added.
extra=true extra_why=""
if [ -f "$tdir/extra.sh" ]; then
    extra_why=$(timeout "$limit" bash "$tdir/extra.sh" "$work/pkg" "$here/lib" "$tdir/start" 2>&1 </dev/null) || extra=false
fi

cp -r "$tdir/hidden/." "$work/pkg/"
cd "$work/pkg" || exit 2
timeout "$limit" blood check >"$work/check.txt" 2>&1 </dev/null
check_code=$?
timeout "$limit" blood --json test >"$work/test.json" 2>"$work/test.err" </dev/null
test_code=$?

python3 -I "$here/lib/verdict.py" "$task" "$tdir/hidden" "$check_code" "$test_code" \
    "$extra" "$extra_why" "$work/test.json" "$work/check.txt" "$work/test.err"
