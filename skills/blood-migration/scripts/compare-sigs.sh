#!/usr/bin/env bash
set -euo pipefail

# Compare std.sig and pkg.sig between two local Blood share/skill directories.
# Usage: bash scripts/compare-sigs.sh <prev-sig-dir> <next-sig-dir>

if [ "$#" -ne 2 ]; then
  echo "Usage: $0 <prev-sig-dir> <next-sig-dir>" >&2
  exit 2
fi

PREV_DIR="$1"
NEXT_DIR="$2"

for name in std.sig pkg.sig; do
  echo "=== Diff: ${name} ==="
  if [ -f "${PREV_DIR}/${name}" ] && [ -f "${NEXT_DIR}/${name}" ]; then
    diff -u "${PREV_DIR}/${name}" "${NEXT_DIR}/${name}" || true
  else
    echo "Missing ${name} in one of the directories; fall back to 'blood map --sig'."
  fi
done
