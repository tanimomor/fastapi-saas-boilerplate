#!/usr/bin/env bash
# After Claude edits a Python file: sort its imports and format it with ruff,
# so formatting never needs a separate step. Never blocks the edit.
input="$(cat)"
file="$(printf '%s' "$input" | python3 -c 'import json, sys; print(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))' 2>/dev/null)"
case "$file" in
  *.py) ;;
  *) exit 0 ;;
esac
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
uv run ruff check --fix --select I --quiet "$file" >/dev/null 2>&1
uv run ruff format --quiet "$file" >/dev/null 2>&1
exit 0
