#!/usr/bin/env bash
set -euo pipefail

# Zero-dependency POSIX installer for https://github.com/LfJohnVo/type-o
REPO_URL="https://github.com/LfJohnVo/type-o"
CLIENT="all"
SKILL="all"
REF="main"
TARGET_ROOT="$(pwd)"
LOCAL_MODE="false"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --client) CLIENT="$2"; shift 2 ;;
    --skill) SKILL="$2"; shift 2 ;;
    --version|--ref) REF="$2"; shift 2 ;;
    --target) TARGET_ROOT="$2"; shift 2 ;;
    --local) LOCAL_MODE="true"; shift ;;
    -h|--help)
      echo "Usage: install.sh [--client antigravity|claude|opencode|cursor|codex|all] [--skill <name>|all] [--version <tag>] [--target <dir>] [--local]"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

TMP_DIR=""
cleanup() {
  if [ -n "$TMP_DIR" ] && [ -d "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
}
trap cleanup EXIT

if [ "$LOCAL_MODE" = "true" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
  SOURCE_SKILLS="$(cd "${SCRIPT_DIR}/.." && pwd)/skills"
else
  TMP_DIR="$(mktemp -d)"
  ARCHIVE="${TMP_DIR}/type-o.tar.gz"
  if [ "$REF" = "main" ]; then
    DOWNLOAD_URL="${REPO_URL}/archive/refs/heads/main.tar.gz"
  else
    DOWNLOAD_URL="${REPO_URL}/archive/refs/tags/${REF}.tar.gz"
  fi
  echo "Downloading ${DOWNLOAD_URL}..."
  curl -fsSL "$DOWNLOAD_URL" -o "$ARCHIVE"
  tar -xzf "$ARCHIVE" -C "$TMP_DIR"
  SOURCE_SKILLS="$(find "$TMP_DIR" -maxdepth 2 -type d -name skills | head -n1)"
fi

if [ -z "${SOURCE_SKILLS:-}" ] || [ ! -d "$SOURCE_SKILLS" ]; then
  echo "ERROR: Could not locate skills/ directory." >&2
  exit 1
fi

dest_for_client() {
  case "$1" in
    antigravity) echo "${TARGET_ROOT}/.gemini/antigravity/skills" ;;
    claude) echo "${TARGET_ROOT}/.claude/skills" ;;
    opencode) echo "${TARGET_ROOT}/.opencode/skills" ;;
    cursor) echo "${TARGET_ROOT}/.cursor/skills" ;;
    codex) echo "${TARGET_ROOT}/.agents/skills" ;;
    *) echo "ERROR: Unsupported client '$1'." >&2; exit 2 ;;
  esac
}

if [ "$CLIENT" = "all" ]; then
  CLIENTS=(antigravity claude opencode cursor codex)
else
  CLIENTS=("$CLIENT")
fi

if [ "$SKILL" = "all" ]; then
  SKILL_PATHS=("$SOURCE_SKILLS"/*)
else
  SKILL_PATHS=("${SOURCE_SKILLS}/${SKILL}")
fi

for c in "${CLIENTS[@]}"; do
  DEST_DIR="$(dest_for_client "$c")"
  mkdir -p "$DEST_DIR"
  for s_path in "${SKILL_PATHS[@]}"; do
    [ -d "$s_path" ] || { echo "ERROR: Skill not found: $s_path" >&2; exit 1; }
    S_NAME="$(basename "$s_path")"
    DEST_SKILL="${DEST_DIR}/${S_NAME}"
    STAGE_DIR="${DEST_DIR}/.${S_NAME}.tmp.$$"
    BACKUP_DIR="${DEST_DIR}/.${S_NAME}.bak.$$"
    rm -rf "$STAGE_DIR" "$BACKUP_DIR"
    cp -a "$s_path" "$STAGE_DIR"
    if [ -e "$DEST_SKILL" ]; then
      mv "$DEST_SKILL" "$BACKUP_DIR"
    fi
    if ! mv "$STAGE_DIR" "$DEST_SKILL"; then
      if [ -e "$BACKUP_DIR" ]; then
        mv "$BACKUP_DIR" "$DEST_SKILL"
      fi
      rm -rf "$STAGE_DIR"
      echo "ERROR: Failed to replace ${DEST_SKILL}." >&2
      exit 1
    fi
    rm -rf "$BACKUP_DIR"
    echo "Installed ${S_NAME} -> ${DEST_SKILL}"
  done
done
