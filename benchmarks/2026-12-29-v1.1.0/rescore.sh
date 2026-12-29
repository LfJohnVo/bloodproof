#!/usr/bin/env bash
# rescore.sh [jobs]: rebuild every submission from its patch, score it, and print lines like those of scores.jsonl.
set -eu
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export here
one() {
    dir=$(mktemp -d)
    trap 'rm -rf "$dir"' EXIT
    cp -r "$here/tasks/$2/start" "$dir/$2"
    (cd "$dir" && git apply --include="$2/*" "$here/submissions/${2%-*}-$1.patch")
    "$here/score.sh" "$dir/$2" "$2" | sed "s/^{/{\"area\": \"${2%-*}\", \"arm\": \"$1\", /"
}
export -f one
for arm in base type-o; do for task in $(ls "$here/tasks"); do echo "$arm $task"; done; done |
    xargs -P "${1:-4}" -L 1 bash -c 'set -eu; one "$0" "$1"' | sort
