#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-all}"
SCOPE="user"
PROJECT_PATH="."
if [[ "${2:-}" == "--project" ]]; then SCOPE="project"; PROJECT_PATH="${3:-.}"; fi
SKILL_NAME="consultation-clarity"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$SCRIPT_DIR/skills/$SKILL_NAME"

usage() { echo "Usage: $0 [claude|codex|all] [--project PATH]"; }

install_to() {
  local destination="$1"
  mkdir -p "$(dirname "$destination")"
  if [[ -e "$destination" ]]; then rm -rf "$destination"; fi
  cp -R "$SOURCE" "$destination"
  echo "Installed $SKILL_NAME to $destination"
}

[[ -f "$SOURCE/SKILL.md" ]] || { echo "Error: skill source not found at $SOURCE" >&2; exit 1; }
[[ "$TARGET" =~ ^(claude|codex|all)$ ]] || { usage; exit 2; }

if [[ "$SCOPE" == "project" ]]; then
  ROOT="$(cd "$PROJECT_PATH" && pwd)"
  CLAUDE_DEST="$ROOT/.claude/skills/$SKILL_NAME"
  CODEX_DEST="$ROOT/.agents/skills/$SKILL_NAME"
else
  CLAUDE_DEST="$HOME/.claude/skills/$SKILL_NAME"
  CODEX_DEST="$HOME/.agents/skills/$SKILL_NAME"
fi

[[ "$TARGET" == "claude" || "$TARGET" == "all" ]] && install_to "$CLAUDE_DEST"
[[ "$TARGET" == "codex" || "$TARGET" == "all" ]] && install_to "$CODEX_DEST"
echo "Installation complete."
