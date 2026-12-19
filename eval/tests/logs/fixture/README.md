# shopfront logs

Application logs for the shopfront stack (services: api, worker, billing, auth), week of 2026-12-07 to 2026-12-13 (UTC).

- `logs/` - daily log files, logfmt, one event per line.
- `archive/` - rotated files.
- `config/logging.yaml` - logging config. Logs are sampled; see the sampler section.
- `scripts/error_report.py` - weekly error report (run from the repo root: `python3 scripts/error_report.py`).

Levels: DEBUG, INFO, WARN, ERROR, FATAL.
