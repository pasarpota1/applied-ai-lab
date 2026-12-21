# Prop firm evaluation simulator

What changes when a drawdown limit follows the highest closing balance? Run the two fictional evaluations from this folder with Python 3.10+.

    python simulate.py --mode fixed --seed 42
    python simulate.py --mode trailing --seed 42
    python -m unittest discover

| Simulated outcome across 10,000 attempts | Fixed | Trailing |
|---|---:|---:|
| Passed | 2,818 | 2,804 |
| Drawdown breach | 1,209 | 2,777 |
| Daily loss breach | 0 | 0 |
| Timed out | 5,973 | 4,419 |
| Fees per observed pass | $283.89 | $285.31 |

Both runs use the same generated paths, including days after an early stop. Many attempts that time out under the fixed rule hit the trailing limit first. The small pass-rate difference is specific to these assumptions.

## Rules and limitations

- Start at zero cumulative profit. Each of 20 independent days earns $250 with probability 0.52 or loses $200 otherwise. All amounts are fictional USD.
- At each close, check a daily loss of $500 or more, then a $1,000 drawdown from zero or the highest close including the starting value, then a profit target of $1,500. A path still active after day 20 times out. Try `--daily-limit 200` to exercise the daily stop.
- Charge $80 per attempt separately from the simulated account. Divide total fees by observed passes, returning `null` when none pass. No payout is modeled.
- The reported standard error estimates sampling variability for a single simulated pass rate under fixed assumptions. The model ignores intraday moves, correlation and changing market conditions. It describes no actual firm, trading record or investment forecast.

Run `python simulate.py --help` to explore the inputs.
