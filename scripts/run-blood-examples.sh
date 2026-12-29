#!/usr/bin/env bash
set -euo pipefail

# Execute `blood check`, `blood lint`, and `blood test` across every example package
# declared in skills/*/SKILL.md metadata.examples.
# Usage: bash scripts/run-blood-examples.sh [--results verification-results.json]

RESULTS_PATH="verification-results.json"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --results)
      RESULTS_PATH="$2"
      shift 2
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

BLOOD_VER="$(blood --version | head -n1)"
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
  if ! (cd "$EX_DIR" && blood check && blood lint && blood test) >"$LOG_FILE" 2>&1; then
    STATUS="fail"
    OVERALL_RC=1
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

python3 - "$BLOOD_VER" "$TMP_NDJSON" "$RESULTS_PATH" "${BLOOD_SIG_DIR:-$HOME/.blood/share/skill}" <<'PY'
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
