---
name: analyze
description: >
  How to get a number right. Use before answering any question that rests on
  data or a measurement, in any language: "is this number right?", "why did it
  drop?", "which one is better?", "how many do we have?", "how much next
  month?", "is it faster now?". Covers checking a figure or a report,
  explaining a change, comparing groups or versions, counting,
  forecasting, and merging, cleaning or deduplicating data. Not for code work that computes nothing from data.
---

# Analyze

In Codex, read the `horizon` skill first. Only this page is in English: keep writing to the person in their language, short notes between steps too.

- When several causes explain a wrong number, reconcile: show how much each one moves it, step by step from the old figure to the new, and check that the steps add up. Name effects that offset each other. Give each step as one measured number in the unit that matters (points, hours, people, money), not a range, per period when it differs.
- Split every effect at the boundaries it crosses: a release or launch date, a month or week edge, a daylight-saving change, a version rollout. Report each side separately with its own number, then the combined one.
- Before crediting what is left over to the cause the person named, rule out the ordinary rhythm of the data: day of week, cycles you can detect in it (weekly, every other week, monthly), holidays, and how many days each period has. Check that the comparison group was untouched by the change (users moving between groups, shared customers, spillover); if it was not, say how much that biases the estimate and give the net effect.
- When a rule decides what is counted or grouped (a filter, a pattern, a key normalization, a mapping, a dedup), check on the data that it does what its name says: count what it catches by group, inspect samples of each, and report how many items it gets wrong.
- Before leading with a comparison between groups (A beats B, this version is faster), check it inside the main segments whose mix differs between the groups (device, region, category, size, plan, period). If the gap reverses or vanishes inside the segments, the within-segment answer is the headline: say the pooled gap comes from the mix, and show the mix and a mix-adjusted figure. If the segments disagree or one shifts at a date, look for a data defect before calling it a tie or "it depends".
- When a conclusion depends on a choice (a cleaning rule, a cutoff, a time window, a split), rerun it under the reasonable alternatives and say whether it still holds. Count what you excluded, group by group, with the reason. For a decision, give a confidence interval or test for each difference it rests on, per segment, and what would settle it.
