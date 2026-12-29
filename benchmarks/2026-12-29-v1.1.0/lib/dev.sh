#!/usr/bin/env bash
# dev.sh <task> <start|reference|broken> : assemble a variant and score it
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
cp -r "$here/tasks/$1/start/." "$d/"
[ "$2" = start ] || cp -r "$here/tasks/$1/$2/." "$d/"
"$here/score.sh" "$d" "$1"
