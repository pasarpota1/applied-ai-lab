import asyncio
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

import ledger
from api import create_app
from journal_mcp import build_server

SAMPLE = (ledger.ROOT / "sample.csv").read_bytes()
CSV = {"Content-Type": "text/csv"}


@pytest.fixture
def db(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "test.db"))
    ledger.meta.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def loaded(db):
    assert ledger.load(db, SAMPLE) == 10
    return db


@pytest.mark.parametrize("question,expected", [
    ("How many trades?", 10), ("trade count", 10), ("How many trades did I close?", 10),
    ("Net profit?", 6100), ("What is my net P&L?", 6100), ("Show total profit", 6100),
    ("  SHOW   ME   NET PNL  ", 6100), ("Net profit for AXQ?", 5000),
    ("Net P&L for BNQ", -3100), ("net profit for czq", 4200),
    ("How many wins?", 5), ("how many trades won", 5), ("winning trades", 5),
    ("How many losses?", 4), ("losing trades?", 4), ("how many trades lost", 4),
    ("What is my win rate?", 50), ("Percentage of winning trades", 50),
    ("Total fees?", 1100), ("How much did I pay in fees?", 1100),
])
def test_questions(loaded, question, expected):
    assert ledger.answer(loaded, question)["value"] == expected


@pytest.mark.parametrize("question", ["delete from trades", "net pnl for UNKNOWN",
                                       "net profit; drop table trades", "buy AXQ", "x" * 121])
def test_reject(loaded, question):
    with pytest.raises(ValueError):
        ledger.answer(loaded, question)
    assert ledger.summary(loaded)["count"] == 10


def test_atomic(loaded):
    duplicate = SAMPLE.replace(b"S001", b"S101")
    with pytest.raises(ValueError, match="rolled back"):
        ledger.load(loaded, duplicate)
    assert ledger.summary(loaded)["count"] == 10


@pytest.mark.parametrize("bad", [b"", b"\xff", SAMPLE.replace(b"AXQ", b"=ABC"),
    SAMPLE.replace(b"2026-01-06", b"2026-13-06"), SAMPLE.replace(b"20,22", b"20,0.123"),
    SAMPLE.replace(b"long", b"bad"), SAMPLE.replace(b"long,10", b"long,-10")])
def test_invalid(db, bad):
    with pytest.raises(ValueError):
        ledger.load(db, bad)
    assert ledger.summary(db)["count"] == 0


def test_api(db):
    with TestClient(create_app(db)) as client:
        assert client.get("/api/report").json()["win_rate"] is None
        assert client.get("/api/sample").content == SAMPLE
        assert client.post("/api/import", content=SAMPLE).status_code == 415
        assert client.post("/api/import", content=b"a" * (ledger.MAX_BYTES + 1), headers=CSV).status_code == 413
        assert client.post("/api/import", content=SAMPLE, headers=CSV).json() == {"imported": 10}
        assert client.post("/api/import", content=SAMPLE, headers=CSV).status_code == 422
        result = client.get("/api/report").json()
        assert result["curve"][-1]["net"] == 6100
        assert result["recent"][0]["trade_id"] == "S010"
        for question in result["examples"]:
            assert client.post("/api/ask", json={"question": question}).status_code == 200
        assert client.post("/api/ask", json={"question": "select 1"}).status_code == 422


def test_mcp(loaded):
    async def run():
        mcp = build_server(loaded)
        tools = await mcp.list_tools()
        assert {t.name for t in tools} == {"journal_summary", "ask_journal"}
        assert all(t.annotations.readOnlyHint for t in tools)
        report = json.loads((await mcp.call_tool("journal_summary", {}))[0].text)
        assert report["count"] == 10 and "recent" not in report
        response = json.loads((await mcp.call_tool("ask_journal", {"question": "Net profit?"}))[0].text)
        assert response["value"] == 6100
    asyncio.run(run())



def test_read_only(loaded, monkeypatch):
    from sqlalchemy.exc import OperationalError
    monkeypatch.delenv("PGHOST", raising=False)
    monkeypatch.setenv("JOURNAL_DB", loaded.url.database)
    reader = ledger.connect(readonly=True)
    assert ledger.summary(reader)["count"] == 10
    with pytest.raises(OperationalError):
        ledger.load(reader, SAMPLE.replace(b"S0", b"S9"))
    assert ledger.summary(loaded)["count"] == 10
    reader.dispose()


def test_stdio(loaded):
    import sys
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=[str(ledger.ROOT / "journal_mcp.py")],
            env={"JOURNAL_DB": loaded.url.database, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                assert len((await session.list_tools()).tools) == 2
                result = await session.call_tool("ask_journal", {"question": "Total fees?"})
                assert not result.isError
                assert json.loads(result.content[0].text)["value"] == 1100
    asyncio.run(asyncio.wait_for(run(), timeout=30))
