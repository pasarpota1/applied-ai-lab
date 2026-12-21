# Applied AI lab

Six small projects explore two questions. How do you know a search result is useful? How can a user ask about data without handing an agent unrestricted database access?

[Open the interactive journal](https://pasarpota1.github.io/applied-ai-lab/) · [Run the full app](journal/) · [Try the retrieval benchmark](search/)

![Closebook showing the results of ten fictional trades](journal/preview.png)

| Project | Try this | What to check |
| --- | --- | --- |
| [Closebook](journal/) | Load the sample CSV and ask “Net profit for AXQ?” | The answer is $50 after fees. Reimporting the same file leaves the ledger unchanged. |
| [Read-only MCP tools](journal/journal_mcp.py) | Call `journal_summary` or `ask_journal` from an MCP client | The tools return aggregates and accept no raw SQL. |
| [Note search](search/) | Ask where to borrow a spare lock | BM25F searches note bodies as well as tags and titles. Compare both rankings on 30 fictional library questions. |
| [Evaluation kit](evalkit/) | Score two sets of recorded responses on identical questions | Compare exact matches, cost and latency. The included model outputs are fictional. |
| [Risk simulation](risk/) | Compare fixed and trailing drawdown limits | Each rule sees the same 10,000 simulated paths. Results depend on the assumptions. |
| [Contract parser](contracts/) | Run the conflicting example | The parser flags ambiguous fields and reports source lines for review. |

## Run the four Python examples

From this directory with Python 3.12, run the following commands. They use the standard library.

```sh
python search/retrieval.py evaluate
python evalkit/compare.py
python risk/simulate.py
python contracts/extract.py conflict
```

For the FastAPI, React, PostgreSQL and MCP setup, see the [journal guide](journal/README.md). The browser preview works on sample data only. Run the complete app locally to import a CSV. Its question parser recognizes a defined set of intents, so it can answer supported questions without calling a hosted model.

## Checks and next steps

The [test workflow](../../actions/workflows/checks.yml) runs the Python tests, builds the TypeScript frontend and checks a fresh PostgreSQL import through Docker Compose. The demos contain fictional records. The search benchmark measures the sample library only.

Next I would test retrieval against questions with multiple relevant notes, measure how often the parser should abstain, and compare the journal’s answers with independently calculated totals on larger datasets.
