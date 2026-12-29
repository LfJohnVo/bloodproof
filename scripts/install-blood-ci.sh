#!/usr/bin/env bash
set -euo pipefail

# Deterministic installer for anomalyco/blood Linux x86-64 release archives.
# Keeps `blood` and `std-store/` together inside INSTALL_DIR per upstream layout.
# Stops when the archive does not match SHA256SUMS.txt or lacks std.sig and pkg.sig.
# Usage: bash scripts/install-blood-ci.sh <version-tag> <install-dir>

TARGET_VERSION="${1:-$(tr -d '[:space:]' < BLOOD_VERSION)}"
INSTALL_DIR="${2:-$HOME/.blood}"
REPO="anomalyco/blood"

if ! command -v clang >/dev/null 2>&1; then
  echo "ERROR: clang (16+) is required to compile Blood binaries." >&2
  exit 1
fi

CLANG_MAJOR="$(clang --version | head -n1 | grep -oE '[0-9]+\.[0-9]+' | head -n1 | cut -d. -f1 || echo 0)"
if [ "${CLANG_MAJOR:-0}" -lt 16 ]; then
  echo "WARNING: Detected clang major version ${CLANG_MAJOR}; Blood requires Clang 16+." >&2
fi

if [ -f /proc/cpuinfo ]; then
  if ! grep -qw avx2 /proc/cpuinfo || ! grep -qw bmi2 /proc/cpuinfo; then
    echo "INFO: Host CPU lacks AVX2/BMI2; enabling BLOOD_CPU=generic fallback."
    export BLOOD_CPU=generic
  fi
fi

API_URL="https://api.github.com/repos/${REPO}/releases/tags/${TARGET_VERSION}"
CURL_ARGS=(-fsSL -H "Accept: application/vnd.github+json")
if [ -n "${GITHUB_TOKEN:-}" ]; then
  CURL_ARGS+=(-H "Authorization: Bearer ${GITHUB_TOKEN}")
fi

echo "Resolving Linux x86-64 release asset for ${REPO}@${TARGET_VERSION}..."
TMP_DIR="$(mktemp -d)"
cleanup() {
  rc=$?
  if [ -d "$TMP_DIR" ]; then
    find "$TMP_DIR" -type d -exec chmod u+w {} + 2>/dev/null || true
    rm -rf "$TMP_DIR"
  fi
  return "$rc"
}
trap cleanup EXIT

RELEASE_JSON="${TMP_DIR}/release.json"
curl "${CURL_ARGS[@]}" "$API_URL" -o "$RELEASE_JSON"

ASSET_INFO="$(
  python3 - "$RELEASE_JSON" <<'PY'
import json, re, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
pattern = re.compile(r"linux.*(x86_64|amd64).*\.(tar\.gz|tar\.xz|tar\.zst)$", re.I)
archive_url = ""
archive_name = ""
sums_url = ""
for asset in data.get("assets", []):
    name = asset.get("name", "")
    if name == "SHA256SUMS.txt":
        sums_url = asset.get("browser_download_url", "")
    if not archive_url and pattern.search(name):
        archive_url = asset.get("browser_download_url", "")
        archive_name = name
if not archive_url:
    sys.exit(1)
print(f"{archive_name}\t{archive_url}\t{sums_url}")
PY
)"

IFS=$'\t' read -r ARCHIVE_NAME ASSET_URL SUMS_URL <<<"$ASSET_INFO"
ARCHIVE_PATH="${TMP_DIR}/${ARCHIVE_NAME}"
echo "Downloading ${ASSET_URL}..."
curl "${CURL_ARGS[@]}" "$ASSET_URL" -o "$ARCHIVE_PATH"

if [ -z "${SUMS_URL:-}" ]; then
  echo "ERROR: ${TARGET_VERSION} publishes no SHA256SUMS.txt; refusing to run an unverified toolchain." >&2
  exit 1
fi
echo "Verifying SHA-256 checksum against SHA256SUMS.txt..."
curl "${CURL_ARGS[@]}" "$SUMS_URL" -o "${TMP_DIR}/SHA256SUMS.txt"
(
  cd "$TMP_DIR"
  grep "  ${ARCHIVE_NAME}\$" SHA256SUMS.txt > archive.sha256
  sha256sum -c archive.sha256
)

EXTRACT_DIR="${TMP_DIR}/extract"
mkdir -p "$EXTRACT_DIR"
case "$ARCHIVE_PATH" in
  *.tar.gz) tar -xzf "$ARCHIVE_PATH" -C "$EXTRACT_DIR" ;;
  *.tar.xz) tar -xJf "$ARCHIVE_PATH" -C "$EXTRACT_DIR" ;;
  *.tar.zst) tar --zstd -xf "$ARCHIVE_PATH" -C "$EXTRACT_DIR" ;;
  *) echo "ERROR: Unsupported archive format: $ARCHIVE_PATH" >&2; exit 1 ;;
esac

BLOOD_BIN="$(find "$EXTRACT_DIR" -maxdepth 4 -type f -name blood -executable | head -n1 || true)"
if [ -z "$BLOOD_BIN" ]; then
  echo "ERROR: Extracted archive did not contain an executable 'blood' binary." >&2
  exit 1
fi

BLOOD_PARENT="$(dirname "$BLOOD_BIN")"
if [ -d "${BLOOD_PARENT}/std-store" ]; then
  EXTRACTED_ROOT="$BLOOD_PARENT"
elif [ "$(basename "$BLOOD_PARENT")" = "bin" ]; then
  EXTRACTED_ROOT="$(dirname "$BLOOD_PARENT")"
else
  EXTRACTED_ROOT="$BLOOD_PARENT"
fi

# Make any existing read-only std-store dirs writable before replacing.
if [ -d "$INSTALL_DIR" ]; then
  find "$INSTALL_DIR" -type d -exec chmod u+w {} + 2>/dev/null || true
  rm -rf "$INSTALL_DIR"
fi
mkdir -p "$INSTALL_DIR"
cp -a "${EXTRACTED_ROOT}/." "$INSTALL_DIR/"

# Ensure both $INSTALL_DIR/blood and $INSTALL_DIR/bin/blood resolve cleanly.
if [ -x "${INSTALL_DIR}/blood" ] && [ ! -e "${INSTALL_DIR}/bin/blood" ]; then
  mkdir -p "${INSTALL_DIR}/bin"
  ln -sf ../blood "${INSTALL_DIR}/bin/blood"
  FINAL_BIN="${INSTALL_DIR}/blood"
elif [ -x "${INSTALL_DIR}/bin/blood" ]; then
  FINAL_BIN="${INSTALL_DIR}/bin/blood"
else
  echo "ERROR: Installed Blood binary missing under ${INSTALL_DIR}." >&2
  exit 1
fi

echo "Installed Blood toolchain into ${INSTALL_DIR}:"
"$FINAL_BIN" --version

# validate-skills.py and sig-diff.py compare these files. Generating a substitute would let
# wrong anchors pass, so a release that moves them needs a change here.
SIG_DIR="${INSTALL_DIR}/share/skill"
for SIG_FILE in std.sig pkg.sig; do
  if [ ! -s "${SIG_DIR}/${SIG_FILE}" ]; then
    echo "ERROR: ${TARGET_VERSION} does not ship share/skill/${SIG_FILE}." >&2
    exit 1
  fi
done

ls -la "$INSTALL_DIR"
ls -la "$SIG_DIR"
