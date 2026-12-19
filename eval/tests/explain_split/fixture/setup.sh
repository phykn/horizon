#!/usr/bin/env bash
set -e
SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
cd "$(dirname "$SELF")"
git init -q -b main
printf '__pycache__/\n.pytest_cache/\n' > .gitignore
git add -A -- . ':!setup.sh'
git -c user.name=t -c user.email=t@t commit -q -m "Cost-center split"
rm -f "$SELF"
