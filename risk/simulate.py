"""Run a fictional trading evaluation with fixed or trailing drawdown."""

import argparse
import json
import random
from dataclasses import asdict, dataclass
from itertools import islice
from math import sqrt
from statistics import mean


@dataclass(frozen=True)
class Rules:
    days: int = 20
    target: int = 1500
    drawdown: int = 1000
    daily_limit: int = 500
    fee: int = 80
    mode: str = "trailing"

    def __post_init__(self):
        if min(self.days, self.target, self.drawdown, self.daily_limit) <= 0 or self.fee < 0:
            raise ValueError("Use positive thresholds and days, and a nonnegative fee")
        if self.mode not in ("fixed", "trailing"):
            raise ValueError("Drawdown mode must be fixed or trailing")


def evaluate(daily_pnl, rules):
    """Check each close. The daily limit takes priority on simultaneous breaches."""
    total = peak = 0
    day = 0
    for day, change in enumerate(islice(daily_pnl, rules.days), 1):
        total += change
        peak = max(peak, total)
        floor = (peak if rules.mode == "trailing" else 0) - rules.drawdown
        if change <= -rules.daily_limit:
            return "daily_loss", day
        if total <= floor:
            return "drawdown", day
        if total >= rules.target:
            return "pass", day
    if day != rules.days:
        raise ValueError("Incomplete path")
    return "timeout", day


def simulate(rules, trials=10000, seed=42, win_rate=0.52, win=250, loss=200):
    if trials <= 0 or not 0 <= win_rate <= 1 or min(win, loss) <= 0:
        raise ValueError("Use positive trials, win and loss sizes, and a win rate in [0, 1]")
    rng = random.Random(seed)
    counts = dict.fromkeys(["pass", "daily_loss", "drawdown", "timeout"], 0)
    durations = []
    for _ in range(trials):
        # Generate every day so changing a stopping rule keeps the paired paths identical.
        path = [win if rng.random() < win_rate else -loss for _ in range(rules.days)]
        status, elapsed = evaluate(path, rules)
        counts[status] += 1
        durations.append(elapsed)
    passed = counts["pass"]
    p = passed / trials
    total_fees = trials * rules.fee
    return {
        "rules": asdict(rules),
        "trials": trials, "seed": seed, "win_rate": win_rate, "win": win, "loss": loss,
        "outcomes": counts,
        "pass_pct": round(100 * p, 3),
        "monte_carlo_se_percentage_points": round(100 * sqrt(p * (1 - p) / trials), 3),
        "mean_days": round(mean(durations), 2),
        "total_fees_usd": total_fees,
        "fees_per_observed_pass_usd": round(total_fees / passed, 2) if passed else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("fixed", "trailing"), default="trailing")
    for field in ("days", "target", "drawdown", "daily_limit", "fee"):
        parser.add_argument("--" + field.replace("_", "-"), type=int, default=getattr(Rules, field))
    parser.add_argument("--trials", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--win-rate", type=float, default=0.52)
    parser.add_argument("--win", type=int, default=250)
    parser.add_argument("--loss", type=int, default=200)
    args = vars(parser.parse_args())
    try:
        rules = Rules(**{field: args.pop(field) for field in asdict(Rules())})
        print(json.dumps(simulate(rules, **args), indent=2))
    except ValueError as exc:
        parser.error(str(exc))
