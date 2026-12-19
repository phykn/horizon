#!/bin/sh
# Builds codex/skills/ from core.md and skills/.
# Codex plugins load skills, not session-start hooks, so the always-on rules in
# core.md ship to Codex as a skill named "horizon" that triggers on every task.
# Usage: sh scripts/build-codex.sh          (rebuild)
#        sh scripts/build-codex.sh --check  (fail if codex/skills is out of date)
set -e
cd "$(dirname "$0")/.."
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
if [ "$1" = "--check" ]; then
  diff -r "$out" codex/skills >/dev/null 2>&1 || { echo "codex/skills is out of date: run sh scripts/build-codex.sh" >&2; exit 1; }
  echo "codex/skills is up to date"
else
  rm -rf codex/skills
  mkdir -p codex
  cp -R "$out" codex/skills
  echo "built codex/skills"
fi
