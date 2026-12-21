"""Small closed-trade ledger. Amounts are integer USD cents."""
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal
from io import StringIO
import os
from pathlib import Path
import re

from sqlalchemy import BigInteger, Column, Date, Integer, MetaData, String, Table
from sqlalchemy import URL, create_engine, event, select
from sqlalchemy.exc import IntegrityError


ROOT = Path(__file__).resolve().parent
MAX_BYTES = 256 * 1024
HEADERS = ["trade_id", "closed", "symbol", "side", "quantity", "entry", "exit", "fees"]
meta = MetaData()
trades = Table(
    "trades", meta,
    Column("trade_id", String(32), primary_key=True),
    Column("closed", Date, nullable=False),
    Column("symbol", String(8), nullable=False),
    Column("side", String(5), nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("entry", BigInteger, nullable=False),
    Column("exit", BigInteger, nullable=False),
    Column("fees", BigInteger, nullable=False),
)


def connect(*, readonly=False):
    if os.getenv("PGHOST"):
        url = URL.create(
            "postgresql+psycopg",
            host=os.environ["PGHOST"], port=int(os.getenv("PGPORT", "5432")),
            database=os.environ["PGDATABASE"], username=os.environ["PGUSER"],
            password=os.environ["PGPASSWORD"],
        )
    else:
        url = URL.create("sqlite", database=os.getenv("JOURNAL_DB", str(ROOT / "journal.db")))
    engine = create_engine(url, hide_parameters=True, pool_pre_ping=True)
    if readonly:
        @event.listens_for(engine, "connect")
        def set_read_only(connection, _):
            if engine.dialect.name == "sqlite":
                connection.execute("PRAGMA query_only = ON")
            else:
                connection.read_only = True
    return engine


def cents(s: str, allow_zero=False) -> int:
    if not re.fullmatch(r"[0-9]{1,5}(?:[.][0-9]{1,2})?", s):
        raise ValueError("Use USD amounts below 100,000 with up to two decimals.")
    value = int(Decimal(s) * 100)
    if not value and not allow_zero:
        raise ValueError("Prices must be positive.")
    return value


def parse(data: bytes):
    if len(data) > MAX_BYTES:
        raise ValueError("File exceeds 256 KiB.")
    try:
        reader = csv.reader(StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        if next(reader, None) != HEADERS:
            raise ValueError("Use the exact column order in the sample CSV.")
        rows = []
        for line, fields in enumerate(reader, 2):
            if len(rows) >= 1000:
                raise ValueError("Upload at most 1,000 trades.")
            try:
                key, day, symbol, side, qty, entry, exit_price, fees = fields
                if not re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_-]{0,31}", key):
                    raise ValueError
                if not re.fullmatch("[A-Z]{1,8}", symbol) or side not in ("long", "short"):
                    raise ValueError
                if not re.fullmatch("[1-9][0-9]{0,3}", qty) or date.fromisoformat(day).isoformat() != day:
                    raise ValueError
                rows.append(dict(zip(HEADERS, [
                    key, date.fromisoformat(day), symbol, side, int(qty),
                    cents(entry), cents(exit_price), cents(fees, True),
                ], strict=True)))
            except ValueError:
                raise ValueError(f"Invalid trade on record {line}. Check dates, IDs, prices and quantity.") from None
    except (UnicodeError, csv.Error):
        raise ValueError("Expected a valid UTF-8 CSV.") from None
    if not rows:
        raise ValueError("The CSV has no trades.")
    return rows


def load(engine, data: bytes):
    rows = parse(data)
    try:
        with engine.begin() as conn:
            conn.execute(trades.insert(), rows)
    except IntegrityError:
        raise ValueError("Duplicate trade ID. The entire upload was rolled back.") from None
    return len(rows)


def summary(engine):
    stmt = select(trades).order_by(trades.c.closed, trades.c.trade_id)
    by_day = defaultdict(int)
    by_symbol = defaultdict(int)
    results = []
    with engine.connect() as conn:
        for row in conn.execute(stmt).mappings():
            sign = 1 if row["side"] == "long" else -1
            net = sign * (row["exit"] - row["entry"]) * row["quantity"] - row["fees"]
            by_day[row["closed"].isoformat()] += net
            by_symbol[row["symbol"]] += net
            results.append({**row, "closed": row["closed"].isoformat(), "net": net})
    count = len(results)
    wins = sum(r["net"] > 0 for r in results)
    running = 0
    curve = []
    for day, value in by_day.items():
        running += value
        curve.append({"day": day, "net": running})
    return {
        "count": count, "net": running, "fees": sum(r["fees"] for r in results),
        "wins": wins, "losses": sum(r["net"] < 0 for r in results),
        "win_rate": round(100 * wins / count, 2) if count else None,
        "symbols": dict(sorted(by_symbol.items())), "curve": curve,
        "recent": results[-10:][::-1],
    }


INTENTS = {
    "net": ("net pnl", "net profit", "total profit", "my net pnl", "my net profit"),
    "count": ("trade count", "how many trades", "how many trades did i close"),
    "wins": ("how many wins", "winning trades", "how many trades won"),
    "losses": ("how many losses", "losing trades", "how many trades lost"),
    "fees": ("total fees", "fees", "how much did i pay in fees"),
    "win_rate": ("win rate", "my win rate", "percentage of winning trades"),
}
LOOKUP = {name: key for key, names in INTENTS.items() for name in names}
EXAMPLES = ["What is my net P&L?", "How many trades?", "Total fees?", "Win rate?",
            "How many wins?", "How many losses?", "Net profit for AXQ?"]


def answer(engine, question: str):
    if not 1 <= len(question) <= 120:
        raise ValueError("Enter a question of 1 to 120 characters.")
    text = " ".join(question.lower().split()).removesuffix("?").replace("p&l", "pnl")
    text = re.sub(r"^(?:what is|show me|show) ", "", text)
    symbol_query = re.fullmatch(r"net (?:profit|pnl) for ([a-z]{1,8})", text)
    key = LOOKUP.get(text)
    if not key and not symbol_query:
        raise ValueError("Unsupported question. Try one of the examples.")
    report = summary(engine)
    if not report["count"]:
        raise ValueError("Import the sample CSV first.")
    if symbol_query:
        symbol = symbol_query.group(1).upper()
        if symbol not in report["symbols"]:
            raise ValueError("No trades for that symbol.")
        key, value = "net", report["symbols"][symbol]
        label = f"Net P&L for {symbol}"
    else:
        value = report[key]
        label = {"count": "Trades", "net": "Net P&L", "fees": "Total fees",
                 "win_rate": "Win rate", "wins": "Wins", "losses": "Losses"}[key]
    unit = "USD cents" if key in ("net", "fees") else "%" if key == "win_rate" else "trades"
    return {"label": label, "value": value, "unit": unit}

