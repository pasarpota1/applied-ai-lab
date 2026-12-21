"""Single-user local dashboard. POST CSV bytes, never a file path."""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

import ledger


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=120)


def create_app(engine):
    @asynccontextmanager
    async def lifespan(_):
        ledger.meta.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Closebook", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

    @app.get("/api/report")
    def report():
        return {**ledger.summary(engine), "examples": ledger.EXAMPLES}

    @app.get("/api/sample")
    def sample():
        return FileResponse(ledger.ROOT / "sample.csv", filename="sample.csv", media_type="text/csv")

    @app.post("/api/import", status_code=201)
    async def upload(request: Request):
        if request.headers.get("content-type", "").split(";")[0] != "text/csv":
            raise HTTPException(415, "Send CSV bytes as text/csv.")
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > ledger.MAX_BYTES:
                raise HTTPException(413, "Upload limit is 256 KiB.")
            raw.extend(chunk)
        try:
            return {"imported": await run_in_threadpool(ledger.load, engine, bytes(raw))}
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None

    @app.post("/api/ask")
    def ask(payload: Question):
        try:
            return ledger.answer(engine, payload.question)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None

    if (ledger.ROOT / "dist/index.html").is_file():
        app.mount("/", StaticFiles(directory=ledger.ROOT / "dist", html=True))
    return app


app = create_app(ledger.connect())
