# tallyo-analytics

Weekly active users (WAU) for the Tallyo apps (web, iOS, Android).

- `raw/events_YYYY-MM-DD.csv.gz` - one file per day, exported by the event
  collector (`collector/`). Columns: `ts, user_id, event, platform, user_agent`.
- `pipeline/wau.py` - computes WAU per ISO week (Monday 00:00 UTC to Sunday
  23:59:59 UTC). A user is active in a week if they have at least one event.
  Run: `python3 pipeline/wau.py raw/` (prints `week_start,wau`).
- `reports/wau_weekly.csv` - the WAU numbers posted to the dashboard each Monday
  by the pipeline version deployed at the time.
- `CHANGELOG.md` - pipeline and collector changes.
