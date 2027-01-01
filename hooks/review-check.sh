#!/bin/sh
# Runs review_check.py with whatever Python there is. Without one the check is off; it never gets in the way.
# On a Mac without the developer tools, /usr/bin/python3 only opens an install window, so leave it alone there.
for p in python3 python py; do
  found=$(command -v "$p" 2>/dev/null) || continue
  if [ "$found" = /usr/bin/python3 ] && [ "$(uname)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1; then continue; fi
  "$p" -c 'import sys; sys.exit(sys.version_info < (3, 7))' >/dev/null 2>&1 || continue
  "$p" -I "$(dirname "$0")/review_check.py" "$1" 2>/dev/null
  exit 0
done
exit 0
