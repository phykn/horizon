"""Weekly marketing report: conversion rate by acquisition channel.

conversion rate = orders attributed to a channel / sessions from that channel
(an order is attributed to the channel of the session it was placed in)
"""
import pandas as pd

sessions = pd.read_csv("data/sessions.csv")
orders = pd.read_csv("data/orders.csv")

df = sessions.merge(orders[["session_id", "order_id"]], on="session_id", how="left")
df["converted"] = df["order_id"].notna()

out = df.groupby("channel").agg(sessions=("session_id", "count"), orders=("converted", "sum"))
out["conv_rate_%"] = (100 * out["orders"] / out["sessions"]).round(2)
print(out.sort_values("conv_rate_%", ascending=False).to_string())
