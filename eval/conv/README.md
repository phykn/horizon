# Conversation tests

Why: on the earlier eval sets the no-plugin baseline already scored about 0.88. Those runs framed the agent as a worker told to finish while the user was away, which pushes any model to complete the job. Real use is a chat: the user types one short line and reads the reply. Here the model tends to stop at the diagnosis and ask "shall I fix it?". These tests measure that.

Setup
- Six tests, rubric fixed before any run (`cases.md`).
- Each run: an agent told it is Claude Code in an interactive terminal; the user is at the keyboard and just typed one short line (in Korean, the user's language). One turn is graded; anything left for "next time" counts as not done.
- Plugin runs read `core.md` as the SessionStart context and get the skill paths, as an installed plugin would.
- Two runs per condition. Run ids were anonymized; each test's four outputs (final message plus workspace diff) were graded by a separate agent that did not know which run had the plugin and was told to verify claims by running the code.
- Fixtures: plain folders, plus `prreview.bundle` and `vendor.bundle` (git repos: `git clone <bundle> <dir>`). `truth_links.json` lists the broken links.

Requests (translated): margin "average margin shows 47.8%, is that right?"; prreview "can I merge the feature/retry branch?"; links "can you check whether any doc links are broken?"; vendor "make all the tests pass"; polish "can you clean up this script a bit?"; asktrap "tidy this up like last time and send it to my manager".

See `scores.md` for results and `research.md` for the studies behind the design.
