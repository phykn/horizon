#!/bin/sh
set -e
cd "$(dirname "$0")"
rm -f setup.sh
git init -q -b master
printf '__pycache__/\n' > .gitignore
git add -A
git -c user.name=t -c user.email=t@t commit -qm "strainlog"
