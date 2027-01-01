#!/bin/sh
# Run before every push to main: installed copies update straight from it.
# Usage: sh scripts/check.sh [base]   base = what people have now (default: origin/main)
cd "$(dirname "$0")/.." || exit 2
base=${1:-origin/main}
bad=0
fail() { echo "FAIL: $*"; bad=1; }
version() { sed -n 's/^ *"version": "\([^"]*\)".*/\1/p' | head -1; }

py=
for p in python3 python py; do "$p" -c '' >/dev/null 2>&1 && { py=$p; break; }; done
[ -n "$py" ] || fail "no Python found (python3, python or py), so the JSON files were not checked"
for f in .claude-plugin/*.json .codex-plugin/*.json .agents/plugins/*.json hooks/*.json; do
  [ -z "$py" ] || "$py" -m json.tool "$f" >/dev/null 2>&1 || fail "$f is not valid JSON"
done
out=$(sh scripts/build-codex.sh --check 2>&1) || fail "$out"

v=$(version < .claude-plugin/plugin.json)
[ "$(version < .codex-plugin/plugin.json)" = "$v" ] || fail ".codex-plugin/plugin.json does not say version $v"
[ "$(head -1 core.md | cut -d: -f1)" = "# horizon $v" ] || fail "the first line of core.md does not say $v"
[ "$(grep -m1 '^## ' CHANGELOG.md)" = "## $v" ] || fail "the newest entry in CHANGELOG.md is not $v"

# Without a new version, 'claude plugin update' tells people they are up to date.
# Git Bash on Windows would rewrite origin/main:.claude-plugin/... as a list of Windows paths.
old=$(MSYS_NO_PATHCONV=1 git show "$base:.claude-plugin/plugin.json" 2>/dev/null | version)
parts="core.md hooks agents skills codex .claude-plugin"
if [ -z "$old" ]; then
  echo "note: no version at $base, so a forgotten version bump would not be noticed"
elif [ "$v" = "$old" ] && [ -n "$(git diff --name-only "$base" -- $parts; git ls-files -o --exclude-standard -- $parts)" ]; then
  fail "the plugin changed since $base but the version is still $v"
fi

if [ -n "$py" ]; then
  out=$("$py" eval/hook/cases.py 2>&1) || fail "the review reminder: $out"
fi

for s in skills/*/; do
  n=$(basename "$s")
  grep -qx "name: $n" "${s}SKILL.md" || fail "${s}SKILL.md must say 'name: $n'"
done
# The Agent Skills format allows 1,024 characters; an app may refuse a longer description.
for f in codex/skills/*/SKILL.md; do
  len=$(awk '/^description: >/{f=1;next} /^[a-z-]+:|^---/{f=0} f{sub(/^ +/,"");n+=length($0)+1} END{print n-1}' "$f")
  [ "$len" -le 1024 ] || fail "the description in $f has $len characters; the limit is 1,024"
done
for n in $(grep -ohE '`[a-z-]+` skill|skills/[a-z-]+' core.md README.md skills/*/*.md codex/skills/horizon/SKILL.md |
           sed -E 's/^skills\///; s/`//g; s/ skill$//' | sort -u); do
  [ -d "codex/skills/$n" ] || fail "a skill named '$n' is mentioned but does not exist"
done

for n in $(grep -ohE 'horizon:[a-z-]+' core.md README.md skills/*/*.md | sed 's/^horizon://' | sort -u); do
  [ -d "codex/skills/$n" ] || [ -f "agents/$n.md" ] || fail "horizon:$n is mentioned but there is no such skill or agent"
done

if command -v claude >/dev/null 2>&1; then
  claude plugin validate . --strict >/dev/null 2>&1 </dev/null || fail "run: claude plugin validate . --strict"
fi

[ "$bad" = 0 ] && echo "ok: $v can be pushed"
exit "$bad"
