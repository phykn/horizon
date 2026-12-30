---
name: analyze
description: >
  How to get a number right. Use before answering anything that rests on data
  or a measurement: "is this number right?", "why did it drop?", "which is
  better?", "how many?", "is it faster now?", a forecast, a merge.
---

# Analyze

**Look for what makes the obvious number wrong**, in every file, archives, configs and comment lines included:

- rows: exact copies, joins that multiply or silently drop rows, placeholder dates, statuses that should not count
- keys: is the cleaned key still unique? Count what a rule catches wrongly
- time: time zones, partial periods, a setting that changes midway
- groups: a mix that differs (device, region, size), a segment that jumps at a date, a few extremes behind an average, tiny groups
- rhythm (weekday, every other week, payday, month length, holidays) and a comparison group the change also touched, before crediting a cause. A large leftover means a cause is still missing

**Compute it all in one script** that you keep: the result by the project's own definition, each cause's effect, what is left out by reason, the spread, the other reasonable choices. It stops loudly on what it cannot place.

**Say:**

- a wrong number: from old to new, one line per cause with its amount, adding up. Never merge two causes; when two pull in opposite directions, give both amounts
- what each problem does to the answer itself, not only to a total: "with the copies left in, B would come first"
- a comparison: the answer inside the segments. If the overall gap reverses there, lead with that and show the mix. Say which gaps are too small to act on
- a measurement: repeats and their spread on the input really used, and the size where the answer flips
- that you got their old number too, when you replace it
- how sure: a range for each difference a decision rests on (a formula, not a simulation), and one line on the other choices you tried, also when the answer held
- what to fix at the source
