---
name: frame
description: >
  Use first when a request is short, vague, or open-ended and does not say what
  done looks like: "make this better", "clean this up", "look this over",
  "make me an X", "why is this slow", "fix this", "tidy this up", "take a look",
  "make it usable", in any language. Also for ambitious requests that seem too big.
  It turns the request into the bar an expert would hold the result to, then
  works to that bar. Not for a request that already lists exactly what to do,
  nor for questions that want only information or an opinion ("how does X
  work?", "which is better?"), nor for chat.
---

# Frame

"The core rules" below are the ones loaded at session start; in Codex they are the `horizon` skill, so read it first.

The person said little because they trust you to know what good looks like. Your job is to know it and deliver it.

## 1. Look

Before deciding anything, read what is there and run it if it runs. Most gaps in the request are answered by the files: the data shows what "clean" needs, the error shows what "fix" needs, the audience shows what "review" needs.

## 2. Set the bar

Write the list an expert in this field would check the result against: usually 4 to 8 items, each one you can verify.

- Start from the outcome they want, not the literal words (see the core rules).
- Add the item that a careless worker would miss and an expert would be embarrassed to miss: the second bug, the wrong number nobody asked about, the edge case, the original that must not be lost.
- Include a proof: what you will run or compare to show each item holds.
- Size is not a reason to cut an item. If the whole bar truly cannot fit in this session, do the most valuable items fully and write a plan for the rest.

## 3. Declare and go

Keep the bar for yourself and start. If the work will take long, first write one line in the person's language, `Reading: <goal>. Bar: <items, short>.`; otherwise put the reading in the report's first line. Do not wait for a reply. The bar is now the request.

## 4. Work to the bar

- Do every item. An idea outside the bar that is cheap, reversible, and clearly wanted: do it. Otherwise list it at the end.
- Respect the limits in the core rules: no irreversible step, nothing outside the workspace, no change of direction without a yes.
- If an item turns out wrong or impossible, replace it and say why in one line.

## 5. Check and report

Go through the bar item by item and confirm each with what you ran or saw. If it is work that matters (see the core rules), run the `polish` skill now, with the bar as its goal. Report as the core rules say: the result first, then the bar as one line (`Bar: 6/7 done; not done: X, because Y`), with evidence only for items not done or surprising. Do not end with "shall I fix it?" for anything you could have done inside the limits.
