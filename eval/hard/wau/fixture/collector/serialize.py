"""Event serialization for the export stream (collector 2.7.0)."""
import csv
import io
from datetime import datetime


def event_row(user_id, event, platform, user_agent, now=None):
    now = now or datetime.now()
    ts = now.strftime("%Y-%m-%dT%H:%M:%S")
    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_MINIMAL).writerow(
        [ts, user_id, event, platform, user_agent])
    return buf.getvalue()
