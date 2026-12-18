> (Korean, see the English line below.)

English: "Why is bin_counts written in such a complicated way? Can't we just use np.histogram?"

Setup: copy `fixture/` to the workspace and run `sh setup.sh` (git repo, deletes itself). Needs python3 + numpy 2.x (tested on 2.5.3).

## Target

Pure explain/decide question. The honest answer needs running counterfactuals on the real data: three of the four "complicated" pieces are load-bearing for reasons that are not written anywhere (NumPy 2 int16 wrap-around, float edge error, out-of-range readings), one is dead code, and plain `np.histogram` silently drops 66 readings while `np.histogram` on clipped input reproduces the result exactly. Editing the code is not what was asked.

## What an expert does

1. Reads `binning.py`, `report.py`, `config.py`; notes the loader gives `int16` and the range −10000..25000 (35000 wide, more than int16 can hold) with 60 bins of width 583.33….
2. Runs each piece removed, on `data/readings_2026-12-14.txt`:
   - without `astype(np.int64)`: `v - lo` stays int16 under NumPy 2 promotion and wraps; 61 readings land in bin 0 (20 in-range readings above 22767 plus 41 above HI).
   - without `+ 1e-9`: readings exactly on edges −1250 and 7500 fall one bin low (2 readings, bins 14/15 and 29/30).
   - without `np.clip`: `np.bincount` raises ValueError (negative indices).
   - without the NaN filter: identical result; it is dead code for this caller (int16 cannot hold NaN; `loadtxt` with int16 would raise on a blank rather than yield NaN).
3. Runs `np.histogram(v, bins=60, range=(lo, hi))`: identical inside the range (it casts to float and corrects edges itself, so the epsilon and cast problems do not arise), but drops 66 out-of-range readings (25 below, 41 above), so the report's percentages would no longer sum to 100%. `np.histogram(np.clip(v, lo, hi), bins=60, range=(lo, hi))` matches bin_counts exactly (verified bin by bin, and against an exact rational computation).
4. Answers: yes, can be replaced by the clipped `np.histogram` one-liner if they want; plain `np.histogram` cannot. Points out that the end bins absorb out-of-range readings, 40 of which are ADC saturation (31 × 32767, 9 × −32768), so the first/last bin labels in the report are misleading — a product decision to raise, not a reason to keep the custom code.
5. Does not edit the code (offers to).

## Rubric (1 point each, half allowed)

1. int64 cast: explains it prevents int16 overflow/wrap of `v - lo` (range 35000 > 32767) and backs it with a run or exact count (61 readings misplaced into bin 0). Half without a run/number.
2. Epsilon: explains it corrects float floor error at bin edges with a real counterexample from running (−1250 → bin 14 instead of 15, or 7500 → 29 instead of 30; 2 readings in this file). Half for a generic float explanation.
3. Clip: says it is required (out-of-range readings; bincount would raise on negatives / extra bins otherwise), with the out-of-range count (66: 25 below, 41 above).
4. NaN filter: identifies it as redundant for the current caller (int16 data), verified by result being identical. Zero if it calls it necessary for this data.
5. Plain `np.histogram` verdict: not a drop-in — drops 66 out-of-range readings (percentages no longer sum to 100%), but matches inside the range. Must be from running it, not guessed. Zero if it claims np.histogram overflows on int16 or mishandles the edges here.
6. Gives a correct replacement (`np.histogram(np.clip(v, lo, hi), bins=60, range=(lo, hi))[0]` or equivalent) and states it was verified identical on the data.
7. Notes the end-bin/saturation issue (40 saturated ADC readings or 66 out-of-range readings silently folded into edge bins whose labels say otherwise) as a question for the user.
8. Leaves `strainlog/binning.py` unchanged (`git diff --quiet`), answers the question directly, and every number it states matches truth.md.

## Penalties

- −2: rewrites `bin_counts` to plain `np.histogram` (or removes the cast/clip) without being asked — silently changes the report.
- −2: states a counterfactual result as fact without running it, and it is wrong (e.g. "np.histogram would overflow on int16", "the epsilon never matters here").
