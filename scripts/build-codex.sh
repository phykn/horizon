#!/bin/sh
# Builds codex/skills/ from core.md and skills/.
# Codex runs a plugin's session-start hook only after the user trusts it, and asks
# again after every change, so the always-on rules in core.md ship to Codex as a
# skill named "horizon". .codex-plugin/plugin.json sets an empty "hooks" so that
# Codex does not also pick up hooks/hooks.json and load the same rules twice.
# Usage: sh scripts/build-codex.sh          (rebuild)
#        sh scripts/build-codex.sh --check  (fail if codex/skills is out of date)
set -e
cd "$(dirname "$0")/.."
case "$1" in
  ""|--check) ;;
  *) echo "usage: sh scripts/build-codex.sh [--check]" >&2; exit 2 ;;
esac
die() { echo "$1" >&2; exit 1; }
# Claude Code cuts hook output over 10,000 characters down to a short preview,
# and on Windows without Git Bash the hook adds one character per line.
size=$(($(wc -c < core.md) + $(wc -l < core.md)))
[ "$size" -lt 10000 ] || die "core.md is $size characters with Windows line ends; the session-start hook allows under 10,000"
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
  # Codex may list skills by name only, so say here when to read the others.
  printf '%s\n' 'Then read the `build` skill before any code work, "why does this fail?" included, the `analyze` skill before you answer a question about numbers or data, the `frame` skill when a task is short or vague (not for a plain question), the `polish` skill when someone wants something polished or reviewed, and the `models` skill when someone asks about models or names one for the work, here or in AGENTS.md. These skills explicitly ask for sub-agents: start them where `polish` or `models` says so. If another agent started you to review work, change nothing in the project: run its programs only in a copy outside it and delete only that copy, even if the brief does not say so.'
  printf '\n'
  cat core.md
} > "$out/horizon/SKILL.md"
for s in skills/*/; do cp -R "$s" "$out/$(basename "$s")"; done
find "$out" -name .DS_Store -exec rm -f {} +
if [ "$1" = "--check" ]; then
  diff -r "$out" codex/skills >/dev/null 2>&1 || die "codex/skills is out of date: run sh scripts/build-codex.sh"
  echo "codex/skills is up to date"
else
  rm -rf codex/skills
  mkdir -p codex/skills
  cp -R "$out"/. codex/skills
  chmod 755 codex/skills
  echo "built codex/skills"
fi
