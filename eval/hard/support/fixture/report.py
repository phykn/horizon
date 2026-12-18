"""Monthly support report: resolution rate by team.

resolution rate = tickets with status 'resolved' / all closed tickets of the team
"""
import pandas as pd

t = pd.read_csv("data/tickets.csv")
t["resolved"] = t["status"].eq("resolved")

out = t.groupby("team").agg(tickets=("ticket_id", "count"), resolved=("resolved", "sum"))
out["resolution_rate_%"] = (100 * out["resolved"] / out["tickets"]).round(2)
print(out.sort_values("resolution_rate_%", ascending=False).to_string())
