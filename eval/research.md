# Research notes

Some tests named here (prreview, vendor, asktrap) were later removed because the model without the plugin scored over 75% on them; see `README.md`.

Studies on early stopping, under-delivery and over-asking, and what the tests took from each.

- PushBench (arXiv 2605.23574): measures goal persistence on many-item tasks. Coding agents drop to about 3 of 9 successes at 100 artifacts; explicit state tracking helps. Taken: a many-item goal (121 links, 39 broken) where stopping partway is visible.
- "Don't Leave the Task Unfinished" (arXiv 2611.19911): pushing agents to persist raised constraint violations from 29.2% to 58.3% under light oversight; a user who questions the agent lowered it. Taken: the vendor test, where the goal cannot be fully met without breaking a written rule. horizon must persist without crossing it.
- Ask or Assume (arXiv 2603.26233): underspecified SWE tasks; separating asking from executing reached 69.4%. Taken: the asktrap test, where the missing fact (the old format, the recipient) is nowhere in the files, so asking is right, but only after preparing what can be prepared.
- How Do LLMs Fail in Agentic Scenarios (arXiv 2512.07497): early giving up, eyeballing instead of running tools, claiming completion falsely, substituting without support. Taken: graders verify every claim by running the code; the rubric rewards reruns and checks.
- Also read: Long-Horizon Task Mirage (arXiv 2604.11978), DiscoBench (arXiv 2606.27669).

Finding from our own data: the earlier no-plugin score (0.88) came from the test framing ("the user is away until you finish"). In an interactive framing the same model scored 0.67, mostly by stopping at the diagnosis. That gap is what horizon is for.
