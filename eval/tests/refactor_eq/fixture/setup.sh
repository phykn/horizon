#!/bin/sh
# Creates the git history: the committed version is the pre-refactor module,
# the working tree keeps the refactored (uncommitted) module and the new names.py.
set -e
mv orderstats/report.py .refactor.tmp
mv .base_report.py orderstats/report.py
git init -q -b master
git add -A -- . ':!setup.sh' ':!.refactor.tmp' ':!orderstats/names.py'
git -c user.name=dev -c user.email=dev@example.com commit -qm "Monthly order reports"
mv .refactor.tmp orderstats/report.py
rm setup.sh
