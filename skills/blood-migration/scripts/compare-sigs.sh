#!/usr/bin/env bash
set -euo pipefail

# Compare std.sig and pkg.sig between two local Blood share/skill directories.
# Each definition is one line, and releases move whole blocks around, so both sides are
# sorted first: an unsorted diff reports every moved line as removed and added.
# Exit 0 even when ordinary diffs exist (diff rc=1); propagate sort and diff errors (rc>1)
# and return non-zero when a required signature file is missing.
# Usage: bash scripts/compare-sigs.sh <prev-sig-dir> <next-sig-dir> > sig.diff

if [ "$#" -ne 2 ]; then
  echo "Usage: $0 <prev-sig-dir> <next-sig-dir>" >&2
  exit 2
fi

PREV_DIR="$1"
NEXT_DIR="$2"
EXIT_CODE=0
SORTED="$(mktemp -d)"
trap 'rm -rf "$SORTED"' EXIT

for name in std.sig pkg.sig; do
  echo "=== Diff: ${name} ==="
  if [ -f "${PREV_DIR}/${name}" ] && [ -f "${NEXT_DIR}/${name}" ]; then
    # Sorted into files, not <(...): there a failed sort would look like an empty file.
    LC_ALL=C sort "${PREV_DIR}/${name}" > "${SORTED}/previous"
    LC_ALL=C sort "${NEXT_DIR}/${name}" > "${SORTED}/next"
    set +e
    diff -U0 --label "previous/${name}" --label "next/${name}" "${SORTED}/previous" "${SORTED}/next"
    DIFF_RC=$?
    set -e
    if [ "$DIFF_RC" -gt 1 ]; then
      echo "ERROR: diff failed for ${name} with status ${DIFF_RC}." >&2
      exit "$DIFF_RC"
    fi
  else
    echo "Missing ${name} in one of the directories; fall back to 'blood map --sig'." >&2
    EXIT_CODE=1
  fi
done

exit "$EXIT_CODE"
