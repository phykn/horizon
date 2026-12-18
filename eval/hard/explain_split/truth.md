# truth: rt_explain_split (verified by running, Python 3.13)

Current behaviour:
- split_amount(1000,[1,1,1]) = [334,333,333]; split_amount(-1000,[1,1,1]) = [-334,-333,-333]
- split_amount(100.6,[1,1]) = [51,50] (float total silently rounded to 101)
- split_amount(Decimal("100.7"),[1,1]) -> AssertionError (int() truncates to 100, assert compares with 100.7)

Naive variants:
- round each share: 1000 over [1,1,1] -> [333,333,333], sum 999
- floor without sign/abs: -1000 -> [-333,-333,-334] (charge was [334,333,333]; not a mirror). This variant passes all 4 existing tests.
- float weights instead of Decimal(str(w)): 738 over [0.1,0.2,0.7] -> [74,147,517] vs correct [74,148,516]; also 748 -> [75,149,524] vs [75,150,523]; 758 -> [76,151,531] vs [76,152,530].
- removing `i` from the sort key: 0 differences over 20,000 random cases (sorted() is stable), so it is redundant.

Tests: 4 tests, none with negative totals, float weights or ties beyond the 3-way even split.
