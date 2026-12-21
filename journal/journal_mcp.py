"""Stdio-only MCP interface. All tools return aggregates and only run SELECT."""
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

import ledger


def build_server(engine):
    mcp = FastMCP("Closebook")
    readonly = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)

    @mcp.tool(annotations=readonly)
    def journal_summary() -> dict:
        """Return aggregate USD cents, counts, daily cumulative net and percent win rate."""
        result = ledger.summary(engine)
        result.pop("recent")
        return result

    @mcp.tool(annotations=readonly)
    def ask_journal(question: str) -> dict:
        """Ask net profit, net profit for SYMBOL, total fees, trade count, wins, losses or win rate."""
        try:
            return ledger.answer(engine, question)
        except ValueError as exc:
            return {"error": str(exc), "examples": ledger.EXAMPLES}

    return mcp


if __name__ == "__main__":
    build_server(ledger.connect(readonly=True)).run(transport="stdio")

