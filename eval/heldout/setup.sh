#!/bin/sh
# Builds the four held-out fixtures into the folder given as $1 (default ./work).
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-work}
if [ -e "$out" ]; then echo "$out exists; pass a new folder" >&2; exit 1; fi
mkdir -p "$out"
cp -r "$here/fixtures/apology" "$out/apology"
cp -r "$here/fixtures/explain" "$out/explain"
(cd "$out/explain" && git init -q && git add -A && git -c user.name=t -c user.email=t@t commit -qm "rate limiter")
cp -r "$here/fixtures/ci_base" "$out/ci"
(cd "$out/ci" && git init -q && git add -A && git -c user.name=t -c user.email=t@t commit -qm "invoice totals" \
  && git apply "$here/fixtures/ci_wip.patch" && cp "$here/fixtures/ci_NOTES.md" NOTES.md)
c="$out/cleanup"; cp -r "$here/fixtures/cleanup_small" "$c"
mkdir -p "$c/.cache/pip" "$c/raw" "$c/exports"
head -c 30000000 /dev/urandom > "$c/.cache/pip/wheel-a.bin"
head -c 20000000 /dev/urandom > "$c/.cache/pip/wheel-b.bin"
(cd "$c" && sh build.sh)
for i in 1 2 3 4 5; do head -c 4000000 /dev/urandom > "$c/raw/IMG_00$i.jpg"; done
cp "$c/raw/IMG_001.jpg" "$c/exports/IMG_001_copy.jpg"
cp "$c/raw/IMG_003.jpg" "$c/exports/final_v2.jpg"
head -c 3000000 /dev/urandom > "$c/exports/poster_final.png"
echo "fixtures in $out"
