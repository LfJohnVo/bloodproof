#!/usr/bin/env bash
set -euo pipefail

# Execute `blood check`, `blood lint`, and `blood test` across every example package
# declared in skills/*/SKILL.md metadata.examples. Examples with a package.lock fetch
# their locked packages first, so the checks and tests themselves run offline.
# Usage: bash scripts/run-blood-examples.sh [--results verification-results.json] [--update-locks]
#   --update-locks  Move each example to the installed Blood version first: its `toolchain`
#                   pin, then its package.lock. A pin or a lock of another version does not compile.
# Exit status: 1 when an example fails a check, 2 when the only problem is that the
# packages of an example could not be fetched, so nobody knows whether it works.

RESULTS_PATH="verification-results.json"
UPDATE_LOCKS="false"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --results)
      if [ "$#" -lt 2 ]; then
        echo "ERROR: --results needs a file path." >&2
        exit 2
      fi
      RESULTS_PATH="$2"
      shift 2
      ;;
    --update-locks)
      UPDATE_LOCKS="true"
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if ! command -v blood >/dev/null 2>&1; then
  echo "ERROR: 'blood' executable not found on PATH." >&2
  exit 1
fi

DISCOVERED="$(
  python3 - <<'PY'
import importlib.util, sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("validate_skills", Path("scripts/validate-skills.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

entries = []
for skill_md in sorted(Path("skills").glob("*/SKILL.md")):
    fm, _ = mod.parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    meta = fm.get("metadata", {})
    raw_examples = str(meta.get("examples", ""))
    for rel in [item.strip() for item in raw_examples.split(",") if item.strip()]:
        ex_dir = skill_md.parent / rel
        if not (ex_dir / "package.blood").is_file():
            print(f"ERROR: Declared example missing package.blood: {ex_dir}", file=sys.stderr)
            sys.exit(1)
        entries.append(f"{skill_md.parent.name}\t{ex_dir.as_posix()}")

if not entries:
    print("ERROR: No declared metadata.examples packages discovered.", file=sys.stderr)
    sys.exit(1)

print("\n".join(entries))
PY
)"

# Official installs keep std.sig and pkg.sig under the active toolchain; the CI installer
# unpacks the release archive straight into ~/.blood.
SIG_DIR="${BLOOD_SIG_DIR:-$HOME/.blood/default/share/skill}"
if [ -z "${BLOOD_SIG_DIR:-}" ] && [ ! -d "$SIG_DIR" ]; then
  SIG_DIR="$HOME/.blood/share/skill"
fi

# Runs one `blood pkg` command. A manifest that this release rejects is a real break (1).
# Any other failure means that the packages could not be fetched (2).
fetch_packages() {
  local OUT RC=0
  OUT="$("$@" 2>&1)" || RC=$?
  printf '%s\n' "$OUT"
  [ "$RC" -ne 0 ] || return 0
  # `blood pkg update` exits 3 when the manifest lacks a Grant.
  if [ "$RC" -eq 3 ] || grep -qE '(package|workspace)\.blood: [0-9]+:[0-9]+: ' <<<"$OUT"; then
    return 1
  fi
  return 2
}

# Runs in a subshell. `set -e` is off on the left of `||`, so every step reports itself.
verify_example() {
  cd "$1" || return 1
  if [ "$UPDATE_LOCKS" = "true" ]; then
    sed -i -E "s/^([[:space:]]*toolchain:[[:space:]]*\")[^\"]+/\1${BLOOD_PIN}/" package.blood || return 1
  fi
  if [ -f package.lock ]; then
    if [ "$UPDATE_LOCKS" = "true" ]; then
      fetch_packages blood pkg update || return
    fi
    fetch_packages blood pkg fetch || return
  fi
  { blood check && blood lint && blood test; } || return 1
}

BLOOD_VER="$(blood --version | head -n1)"
BLOOD_PIN="$(grep -oE '[0-9]+\.[0-9]+\.[0-9]+' <<<"$BLOOD_VER" | head -n1)"
TMP_NDJSON="$(mktemp)"
trap 'rm -f "$TMP_NDJSON"' EXIT

OVERALL_RC=0
COUNT=0
while IFS=$'\t' read -r SKILL_NAME EX_DIR; do
  [ -n "$EX_DIR" ] || continue
  COUNT=$((COUNT + 1))
  EX_NAME="$(basename "$EX_DIR")"
  START_TS="$(date +%s)"
  STATUS="pass"
  LOG_FILE="$(mktemp)"

  echo "==> Verifying ${SKILL_NAME}/${EX_NAME}"
  RC=0
  (verify_example "$EX_DIR") >"$LOG_FILE" 2>&1 || RC=$?
  if [ "$RC" -ne 0 ]; then
    STATUS="fail"
    [ "$OVERALL_RC" -eq 1 ] || OVERALL_RC="$RC" # a failed check outweighs missing packages
  fi
  cat "$LOG_FILE"
  END_TS="$(date +%s)"
  DURATION=$((END_TS - START_TS))

  python3 - "$SKILL_NAME" "$EX_NAME" "$EX_DIR" "$STATUS" "$DURATION" "$LOG_FILE" >>"$TMP_NDJSON" <<'PY'
import json, sys
from pathlib import Path
skill, ex_name, ex_dir, status, duration, log_file = sys.argv[1:7]
snippet = Path(log_file).read_text(encoding="utf-8", errors="replace")[-1200:]
print(json.dumps({
    "skill": skill,
    "example": ex_name,
    "path": ex_dir,
    "status": status,
    "duration_seconds": int(duration),
    "log_tail": snippet if status == "fail" else "",
}))
PY
  rm -f "$LOG_FILE"
done <<< "$DISCOVERED"

if [ "$COUNT" -eq 0 ]; then
  echo "ERROR: Executed zero Blood example packages." >&2
  exit 1
fi

python3 - "$BLOOD_VER" "$TMP_NDJSON" "$RESULTS_PATH" "$SIG_DIR" <<'PY'
import hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

def sha256_or_empty(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""

blood_ver, ndjson_path, out_path, sig_dir_str = sys.argv[1:5]
sig_dir = Path(sig_dir_str)
entries = [json.loads(line) for line in Path(ndjson_path).read_text(encoding="utf-8").splitlines() if line.strip()]
by_skill = {}
for e in entries:
    sk = by_skill.setdefault(e["skill"], {"status": "pass", "examples": 0, "duration_seconds": 0})
    sk["examples"] += 1
    sk["duration_seconds"] += e["duration_seconds"]
    if e["status"] != "pass":
        sk["status"] = "fail"

payload = {
    "blood_version_output": blood_ver,
    "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "std_sig_sha256": sha256_or_empty(sig_dir / "std.sig"),
    "pkg_sig_sha256": sha256_or_empty(sig_dir / "pkg.sig"),
    "overall_status": "pass" if entries and all(e["status"] == "pass" for e in entries) else "fail",
    "examples": entries,
    "skills": by_skill,
}
Path(out_path).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
print(f"Wrote {out_path} ({len(entries)} examples, status={payload['overall_status']}).")
PY

if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  python3 - "$RESULTS_PATH" >>"$GITHUB_STEP_SUMMARY" <<'PY'
import json, sys
from pathlib import Path
data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(f"### Blood Example Verification (`{data['overall_status'].upper()}`)")
print("")
print("| Skill | Example | Status | Duration |")
print("| :--- | :--- | :--- | ---: |")
for e in data["examples"]:
    icon = "PASS" if e["status"] == "pass" else "FAIL"
    print(f"| `{e['skill']}` | `{e['example']}` | {icon} | {e['duration_seconds']}s |")
PY
fi

exit "$OVERALL_RC"
