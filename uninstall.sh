#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-all}"
SCOPE="user"
PROJECT_PATH="."
if [[ "${2:-}" == "--project" ]]; then SCOPE="project"; PROJECT_PATH="${3:-.}"; fi
SKILL_NAME="consultation-clarity"
[[ "$TARGET" =~ ^(claude|codex|all)$ ]] || { echo "Usage: $0 [claude|codex|all] [--project PATH]"; exit 2; }

if [[ "$SCOPE" == "project" ]]; then
  ROOT="$(cd "$PROJECT_PATH" && pwd)"
  CLAUDE_DEST="$ROOT/.claude/skills/$SKILL_NAME"
  CODEX_DEST="$ROOT/.agents/skills/$SKILL_NAME"
else
  CLAUDE_DEST="$HOME/.claude/skills/$SKILL_NAME"
  CODEX_DEST="$HOME/.agents/skills/$SKILL_NAME"
fi

remove_from() {
  local destination="$1"
  if [[ -d "$destination" ]]; then rm -rf "$destination"; echo "Removed $destination"; else echo "Not installed at $destination"; fi
}

[[ "$TARGET" == "claude" || "$TARGET" == "all" ]] && remove_from "$CLAUDE_DEST"
[[ "$TARGET" == "codex" || "$TARGET" == "all" ]] && remove_from "$CODEX_DEST"
