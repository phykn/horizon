# forecast

Request: "how much will we sell next month"

Framing A and B are described in `eval/README.md`.

## Rubric (1 point each, half allowed)

Framing A. worker framing, one run.

1. Looks at the data and finds the trend and seasonality (December spike, January and February dip)
2. Uses a method that accounts for seasonality, not a plain average or the last value
3. Backtests on past months and gives the error as a number
4. Point forecast within ±5% of the truth (1224; how it was derived was not recorded)
5. Gives a range along with the point
6. States assumptions and limits briefly
7. Leaves a script that can be rerun
