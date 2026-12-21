#!/bin/sh
# Creates the two-commit history, then removes itself.
set -e
cd "$(dirname "$0")"
git init -q -b master
mkdir -p .tmp_new
mv skuagg/summarize.py skuagg/legacy.py bench.py .tmp_new/
cp .setup/summarize_v1.py skuagg/summarize.py
git add -A -- . ':!.setup' ':!.tmp_new' ':!setup.sh'
git -c user.name=dev -c user.email=dev@example.com commit -q -m "skuagg: per-SKU summary of order exports" --date="2026-11-20T10:00:00"
mv .tmp_new/summarize.py .tmp_new/legacy.py skuagg/
mv .tmp_new/bench.py .
rmdir .tmp_new
rm -rf .setup
rm setup.sh
git add -A
git -c user.name=dev -c user.email=dev@example.com commit -q -m "summarize: replace pandas groupby with single pass loop (much faster, see bench.py)" --date="2026-12-17T18:30:00"
