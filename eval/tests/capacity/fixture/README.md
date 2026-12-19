# ingest-01 storage

Host `ingest-01` runs the ingest service (as user `ingest`) and writes everything to the
`/data` volume (2 TB, ext4). Hourly `df` samples for `/data` are exported to
`metrics/disk_usage.csv` (UTC timestamps, bytes). A few hourly samples are missing
when the exporter restarted.

- `ops/` - service environment file and the nightly cleanup script (cron, 02:05 local, America/Chicago)
- `logs/cleanup.log` - output of the cleanup cron job
- `monitoring/forecast.py` - capacity forecast used by the weekly ops report
- `CHANGELOG.md` - ops changes on this host

Ops wants to know how long `/data` has before it is full.
