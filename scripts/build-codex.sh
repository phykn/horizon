#!/bin/sh
# Builds codex/skills/ from core.md and skills/.
# Codex runs a plugin's session-start hook only after the user trusts it, so the
# always-on rules in core.md ship to Codex as a skill named "horizon" that triggers
# on every task. .codex-plugin/plugin.json sets an empty "hooks" so that Codex does
# not also pick up hooks/hooks.json and load the same rules twice.
# Usage: sh scripts/build-codex.sh          (rebuild)
#        sh scripts/build-codex.sh --check  (fail if codex/skills is out of date)
set -e
cd "$(dirname "$0")/.."
case "$1" in
  ""|--check) ;;
  *) echo "usage: sh scripts/build-codex.sh [--check]" >&2; exit 2 ;;
esac
# Claude Code cuts hook output over 10,000 characters down to a short preview.
size=$(wc -c < core.md)
[ "$size" -lt 10000 ] || { echo "core.md is $size bytes; the session-start hook allows under 10,000" >&2; exit 1; }
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mkdir -p "$out/horizon"
{
  printf '%s\n' '---'
  printf '%s\n' 'name: horizon'
  printf '%s\n' 'description: >'
  printf '%s\n' '  Use for every task request (build, fix, analyze, review, write, check numbers),'
  printf '%s\n' '  in any language, to deliver finished expert-level work instead of stopping early'
  printf '%s\n' '  at a diagnosis or a question. Read it before starting the task.'
  printf '%s\n' '---'
  printf '\n'
  cat core.md
} > "$out/horizon/SKILL.md"
for s in skills/*/; do cp -R "$s" "$out/$(basename "$s")"; done
find "$out" -name .DS_Store -exec rm -f {} +
if [ "$1" = "--check" ]; then
  diff -r "$out" codex/skills >/dev/null 2>&1 || { echo "codex/skills is out of date: run sh scripts/build-codex.sh" >&2; exit 1; }
  echo "codex/skills is up to date"
else
  rm -rf codex/skills
  mkdir -p codex/skills
  cp -R "$out"/. codex/skills
  chmod 755 codex/skills
  echo "built codex/skills"
fi
