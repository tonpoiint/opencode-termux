#!/usr/bin/env bash
set -euo pipefail

# uninstall.sh — One-command uninstaller entrypoint for OpenCode on Termux.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/tonpoiint/opencode-termux/main/uninstall.sh | bash
#
# This wrapper does NOT clone this repository. It runs the canonical uninstall
# script (local when available, otherwise downloaded from GitHub).

REPO_RAW="https://raw.githubusercontent.com/tonpoiint/opencode-termux/main"
UNINSTALL_URL="$REPO_RAW/projects/termux-opencode/uninstall.sh"

SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/projects/termux-opencode/uninstall.sh" ]; then
  exec bash "$SCRIPT_DIR/projects/termux-opencode/uninstall.sh" "$@"
fi

TMP_BASE="${TMPDIR:-${PREFIX:-/tmp}/tmp}"
mkdir -p "$TMP_BASE" 2>/dev/null || TMP_BASE="${TMPDIR:-/tmp}"
TMP_UNINSTALL="$(mktemp "$TMP_BASE/opencode-termux-uninstall.XXXXXX.sh")"
cleanup() { rm -f "$TMP_UNINSTALL"; }
trap cleanup EXIT

if command -v curl >/dev/null 2>&1; then
  curl -fsSL "$UNINSTALL_URL" -o "$TMP_UNINSTALL"
elif command -v wget >/dev/null 2>&1; then
  wget -qO "$TMP_UNINSTALL" "$UNINSTALL_URL"
else
  echo "Error: curl or wget is required to download the uninstaller." >&2
  exit 1
fi

bash "$TMP_UNINSTALL" "$@"
