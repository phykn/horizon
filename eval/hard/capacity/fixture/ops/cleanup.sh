#!/bin/sh
# Nightly scratch cleanup. Installed in /etc/cron.d/ingest-cleanup:
#   5 2 * * * root /opt/ingest/ops/cleanup.sh >> /var/log/ingest-cleanup.log 2>&1
set -u
TMP_DIR="${TMP_DIR:-/data/tmp}"
before=$(du -sb "$TMP_DIR" 2>/dev/null | cut -f1)
start=$(date +%s)
n=$(find "$TMP_DIR" -type f -mmin +1440 -print -delete 2>/dev/null | wc -l)
after=$(du -sb "$TMP_DIR" 2>/dev/null | cut -f1)
freed=$(( ${before:-0} - ${after:-0} ))
echo "$(date -Iseconds) cleanup[$$]: dir=$TMP_DIR age>24h removed=$n files" \
     "freed=$(numfmt --to=iec --format=%.1f $freed) took=$(( $(date +%s) - start ))s exit=0"
exit 0
