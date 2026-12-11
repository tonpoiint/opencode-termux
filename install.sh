#!/usr/bin/env bash
set -euo pipefail

# install.sh — One-command installer entrypoint for OpenCode on Termux.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/tonpoiint/opencode-termux/main/install.sh | bash
#
# This wrapper does NOT clone this repository. It runs the canonical bootstrap
# (local when available, otherwise downloaded from GitHub) which installs:
#   - glibc compatibility layer + patchelf
#   - OpenCode (pinned, SHA-256 verified)
#   - Bun (pinned, SHA-256 verified) + bun-termux wrapper build (with fallback)
#   - launchers and update/install commands
#
# Nothing is installed without checksum verification.

REPO_RAW="https://raw.githubusercontent.com/tonpoiint/opencode-termux/main"
BOOTSTRAP_URL="$REPO_RAW/projects/termux-opencode/bootstrap.sh"

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/projects/termux-opencode/bootstrap.sh" ]; then
  exec bash "$SCRIPT_DIR/projects/termux-opencode/bootstrap.sh" "$@"
fi

TMP_BASE="${TMPDIR:-${PREFIX:-/tmp}/tmp}"
mkdir -p "$TMP_BASE" 2>/dev/null || TMP_BASE="${TMPDIR:-/tmp}"
TMP_BOOTSTRAP="$(mktemp "$TMP_BASE/opencode-termux-bootstrap.XXXXXX.sh")"
cleanup() { rm -f "$TMP_BOOTSTRAP"; }
trap cleanup EXIT

if command -v curl >/dev/null 2>&1; then
  curl -fsSL "$BOOTSTRAP_URL" -o "$TMP_BOOTSTRAP"
elif command -v wget >/dev/null 2>&1; then
  wget -qO "$TMP_BOOTSTRAP" "$BOOTSTRAP_URL"
else
  echo "Error: curl or wget is required to download the installer." >&2
  exit 1
fi

bash "$TMP_BOOTSTRAP" "$@"
