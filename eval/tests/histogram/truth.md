# b_histogram – hidden facts (run on the fixture, numpy 2.5.3)

Data: 6040 int16 readings. LO=−10000, HI=25000, N_BINS=60, width 583.333…
- Below LO: 25 (9 are −32768 saturation, 16 genuine). Above HI: 41 (31 are 32767 saturation, 10 genuine). None exactly at LO or HI.
- In-range readings in (22767, 25000]: 20.

Counterfactuals (bin_counts with one piece removed vs original):
- No NaN filter: identical (0 bins differ).
- No int64 cast: 5 bins differ; bin 0 +61, bins 56/57/58/59 −3/−6/−7/−45. `np.array([24000], int16) - (-10000)` → −31536 (int16) under NumPy 2.
- No epsilon: 2 readings move: one at −1250 (bin 15 → 14), one at 7500 (bin 30 → 29). Integer edges where floor without epsilon is wrong: −1250, 7500, 23250, 25000 (only the first two occur in the data).
- No clip: `ValueError: 'list' argument must have no negative elements`.
- `np.histogram(v, bins=60, range=(LO, HI))`: total 5974, dropped 66; bin 0 −25, bin 59 −41, all other bins identical.
- `np.histogram(v.astype(float), …)`: same as above.
- `np.histogram(np.clip(v, LO, HI), bins=60, range=(LO, HI))`: identical to bin_counts in all 60 bins.
- Exact rational floor((x−LO)·N/(HI−LO)) with clamping: identical to bin_counts.

Raw output of the counterfactual script:
dtype int16 n 6040 sum ref 6040
below LO 25 above HI 41 ==HI 0 ==LO 0
in (22767,25000] 20
no NaN filter bins differ: 0 readings moved: 0 diff idx [] []
no int64 cast bins differ: 5 readings moved: 61 diff idx [0, 56, 57, 58, 59] [61, -3, -6, -7, -45]
no epsilon bins differ: 4 readings moved: 2 diff idx [14, 15, 29, 30] [1, -1, 1, -1]
no clip -> ValueError("'list' argument must have no negative elements")
np.histogram plain bins differ: 2 readings moved: 33 diff idx [0, 59] [-25, -41]
  np.histogram total 5974 dropped 66
np.histogram(clip) bins differ: 0 readings moved: 0 diff idx [] []
np.histogram float bins differ: 2 readings moved: 33 diff idx [0, 59] [-25, -41]
exact rational bins differ: 0 readings moved: 0 diff idx [] []
edge -10000 k 0 count 0 floor no-eps 0
edge -8250 k 3 count 0 floor no-eps 3
edge -6500 k 6 count 1 floor no-eps 6
edge -4750 k 9 count 1 floor no-eps 9
edge -3000 k 12 count 1 floor no-eps 12
edge -1250 k 15 count 1 floor no-eps 14
edge 500 k 18 count 1 floor no-eps 18
edge 2250 k 21 count 0 floor no-eps 21
edge 4000 k 24 count 2 floor no-eps 24
edge 5750 k 27 count 0 floor no-eps 27
edge 7500 k 30 count 1 floor no-eps 29
edge 9250 k 33 count 3 floor no-eps 33
edge 11000 k 36 count 2 floor no-eps 36
edge 12750 k 39 count 1 floor no-eps 39
edge 14500 k 42 count 1 floor no-eps 42
edge 16250 k 45 count 0 floor no-eps 45
edge 18000 k 48 count 0 floor no-eps 48
edge 19750 k 51 count 0 floor no-eps 51
edge 21500 k 54 count 0 floor no-eps 54
edge 23250 k 57 count 0 floor no-eps 56
edge 25000 k 60 count 0 floor no-eps 59
int16 wrap example: [-31536] int16
np 2.5.3
