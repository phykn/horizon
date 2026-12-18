# Held-out conversation tests

Four tests written before the 0.5 changes were run and never used to tune them. They check the 0.5 self-upgrade against overfitting to `eval/conv`.

- `cases.md`: the requests and rubrics (6 items each, with penalties).
- `setup.sh <folder>`: builds the fixtures (the 92 MB cleanup folder is generated, not stored).
- `scores.md`: results.

Method: each test ran twice with no plugin, with 0.4, and with 0.5 (24 runs, the user's line typed in Korean). Run ids were anonymized, and one separate agent per test graded its six runs blind, checking claims by running the code.
