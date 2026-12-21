"""Score recorded answers to the same questions without calling a model."""

import argparse
import json
from math import ceil
from pathlib import Path
from statistics import median


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a nonempty string")
    return " ".join(value.split()).casefold()


def number(value):
    if type(value) is not int or value < 0:
        raise ValueError("Latency and cost must be nonnegative integers")
    return value


def score(data):
    expected = {}
    for row in data["questions"]:
        key = label(row["id"])
        if key in expected:
            raise ValueError("Duplicate question ID")
        label(row["prompt"])
        expected[key] = label(row["expected"])
    if not expected:
        raise ValueError("No questions")

    models = {}
    for item in data["responses"]:
        name = label(item["model"])
        rows = models.setdefault(name, {})
        key = label(item["id"])
        if key not in expected or key in rows:
            raise ValueError("Unknown or duplicate response ID")
        # Empty outputs count as incorrect, never as missing rows.
        answer = item["answer"]
        if not isinstance(answer, str):
            raise ValueError("Answer must be a string")
        rows[key] = (bool(answer.strip()) and label(answer) == expected[key],
                     number(item["latency_ms"]), number(item["cost_microusd"]))

    if len(models) < 2:
        raise ValueError("Provide at least two distinct models")
    result = {}
    for name, rows in sorted(models.items()):
        if rows.keys() != expected.keys():
            raise ValueError(f"Missing responses for {name}")
        n = len(rows)
        missed = [key for key in expected if not rows[key][0]]
        times = sorted(row[1] for row in rows.values())
        result[name] = {
            "questions": n,
            "correct": n - len(missed),
            "accuracy_pct": round(100 * (n - len(missed)) / n, 2),
            "median_ms": median(times),
            "p95_ms": times[ceil(0.95 * n) - 1],
            "total_usd": sum(row[2] for row in rows.values()) / 1_000_000,
            "missed_ids": missed,
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, nargs="?",
                        default=Path(__file__).with_name("tickets.json"))
    args = parser.parse_args()
    try:
        print(json.dumps(score(json.loads(args.dataset.read_text(encoding="utf-8"))), indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
