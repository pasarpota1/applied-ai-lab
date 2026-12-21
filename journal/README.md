# Closebook

Closebook is a local journal for small sets of closed trades. Upload a CSV, review daily profit after fees, compare symbols and ask questions such as “Net profit for AXQ?” The included ten trades and three symbols are fictional. No brokerage account or API key is needed.

![Closebook showing ten fictional trades and a 50% win rate](preview.png)

## Try the sample

Run from this directory with Python 3.12 or 3.13, [uv](https://docs.astral.sh/uv/) and Node.js 22.12 or newer.

```sh
uv sync --locked
npm ci --ignore-scripts
npm run build
uv run --locked uvicorn api:app --host 127.0.0.1 --port 8000
```

Open [localhost:8000](http://localhost:8000) and click **Load sample trades**. The dashboard should show $61 net profit, $11 in fees and a 50% win rate. Try **Win rate?** and **Net profit for AXQ?** The latter returns $50. Import the same file again to see the duplicate check in action. The trade count stays at ten.

The local default is SQLite in `journal.db`. Set `JOURNAL_DB` to a new file path to try a separate dataset. Use the same path for the API and MCP client. Both services switch to PostgreSQL when `PGHOST` is set.

## Use PostgreSQL

Docker Compose builds the React interface and FastAPI server, initializes PostgreSQL 17 in a named volume and publishes only the web service on the loopback interface. Supply a random local password via the environment. Keep the same value while reusing the database volume.

Run this in a POSIX shell.

```sh
export JOURNAL_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(32))')"
docker compose up --build
```

For PowerShell, use the following commands.

```powershell
$env:JOURNAL_PASSWORD = python -c "import secrets; print(secrets.token_hex(32))"
docker compose up --build
```

To use an existing PostgreSQL test database, set `PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` and optionally `PGPORT`. The web service needs permission to create and write the trades table. For a standalone MCP deployment, use a separate account with SELECT access only. Avoid exposing this single-user demo to a network. It has no login or tenant isolation.

## Import contract

[sample.csv](sample.csv) shows the column order. The server accepts UTF-8, up to 256 KiB and 1,000 rows per request. Each row represents one closed position. Use unique alphanumeric IDs of up to 32 characters, ISO dates, uppercase symbols of up to eight letters, side `long` or `short`, and a whole quantity from 1 to 9,999. Entry and exit must be positive. Fees are nonnegative. Dollar amounts must be below 100,000 with up to two decimal places.

Validation happens before insertion. A duplicate ID, including a repeat within the same batch, rolls back the whole transaction. Money is stored as integer cents. Net profit equals quantity times the difference between exit and entry for longs, with the price difference reversed for shorts. Fees come off both. The win rate counts positive outcomes divided by all closed positions, including flat trades. The line chart groups results by close date and accumulates the daily totals. It does not estimate account value or open-position exposure.

## API and questions

| Route | What it does |
| --- | --- |
| `GET /api/sample` | Downloads the fictional CSV |
| `POST /api/import` | Accepts the CSV as raw bytes with content type `text/csv` |
| `GET /api/report` | Returns aggregates, a daily series, ten recent trades and supported examples |
| `POST /api/ask` | Accepts a JSON object with one `question` string |

```sh
curl -H 'Content-Type: text/csv' --data-binary @sample.csv http://127.0.0.1:8000/api/import
curl -H 'Content-Type: application/json' -d '{"question":"Total fees?"}' http://127.0.0.1:8000/api/ask
```

The question parser matches a small vocabulary for profit, trade count, wins, losses, fees, win rate and profit by symbol. Unsupported phrasing returns an error. The input never becomes SQL or a model prompt. Both interfaces read the same report through SQLAlchemy. The report loads the full dataset into memory, appropriate for a small local journal.

## Read-only MCP tools

Start the web service once and load the sample first. Configure a local MCP client to run `uv` with the arguments `--directory`, the absolute path to this directory, `run`, `--locked`, `python`, `journal_mcp.py`. For the running Compose stack, use `docker compose exec -T web python journal_mcp.py` with this directory as the working directory. The server communicates over standard input and output.

- `journal_summary` returns aggregate results and the daily series, excluding individual trade rows.
- `ask_journal` accepts a single supported question and returns the label, numeric result and unit.

The server exposes no write tools and opens a query-only SQLite connection or read-only PostgreSQL transactions. An external MCP client can send returned summaries to its model provider. Use fictional data.

## Verification

Run `uv run --locked pytest -q` and `npm run build`. The SQLite suite includes 20 question variants, malformed CSV rows, rollbacks, API responses, write refusal on a read-only connection and an MCP client that starts a real stdio server process. For a PostgreSQL smoke test, run Compose, load the sample, verify the figures above and try a duplicate upload. The SQLite tests do not exercise Docker or PostgreSQL.

