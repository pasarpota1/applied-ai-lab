# Offline model comparison

Two fictional models route the same five support tickets. Which errors does the cheaper one make? Run these commands from this folder with Python 3.10+.

    python compare.py
    python -m unittest discover

| Synthetic response set | Correct | Median | p95 | Total USD |
|---|---:|---:|---:|---:|
| fixture-a | 3/5 | 120 ms | 600 ms | 0.0001 |
| fixture-b | 5/5 | 190 ms | 280 ms | 0.0005 |

The cheaper fixture sends a sign-in problem to billing and produces an empty answer on an import ticket. These numbers illustrate scoring only. Five fictional tickets cannot establish real model performance. With five observations the nearest-rank 95th percentile is simply the maximum.

## Compare an existing run

Use `python compare.py /path/to/local.json` with the shape of [tickets.json](tickets.json). Supply unique questions and one response per model per ID. Include every failed request as an empty answer with the observed cost and latency. Use integer milliseconds and millionths of a US dollar. Keep real logs outside the repository and exclude credentials and personal data.

Exact label matching ignores case and excess whitespace. Free-form answers need a different rubric. Keep prompts, expected labels and measurement conditions fixed across models. The script rejects partial or duplicate coverage before reporting results. No requests leave your computer.
