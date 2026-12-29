"""Secure AI gateway: local synthetic demo or explicitly enabled Vertex AI."""
from __future__ import annotations

import asyncio
import json
import logging
import secrets
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field
from .config import settings
from .guardrails import GuardrailGateway

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("gateway")
SYSTEM_POLICY = "You assist with general cloud architecture questions. Do not disclose confidential data or execute actions."
POLICY_VERSION = "2026-12-v2"
MAX_BODY_BYTES = 140_000

class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=1, max_length=32000)

class LocalBudget:
    """Single-process admission limits; not a distributed spend quota."""
    def __init__(self, limit: int):
        self.limit = limit
        self.window = deque()
    def admit(self, now: float) -> bool:
        while self.window and now - self.window[0] >= 60:
            self.window.popleft()
        if len(self.window) >= self.limit:
            return False
        self.window.append(now)
        return True

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.guard = GuardrailGateway(max_prompt_length=settings.max_prompt_length)
    app.state.budget = LocalBudget(settings.rate_limit_per_minute)
    app.state.concurrent = asyncio.Semaphore(settings.max_concurrent)
    app.state.counts = {k: 0 for k in ("blocked", "redacted", "allowed", "error", "limited")}
    if settings.mode == "vertex":
        import google.auth
        credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        app.state.credentials = credentials
    yield

app = FastAPI(title="Secure AI Sandbox | Policy Gateway", version="2.0.0", lifespan=lifespan)

@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Do not echo rejected prompt text, secret fields or validation input.
    return JSONResponse({"detail": "Invalid request. Provide only a valid prompt."}, status_code=422)

@app.middleware("http")
async def security_headers(request, call_next):
    request.state.request_id = str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

def authorize(request):
    key = settings.gateway_api_key.get_secret_value()
    if key and not secrets.compare_digest(request.headers.get("X-API-Key", ""), key):
        raise HTTPException(401, "Authentication required")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/ready")
async def ready():
    return {"status": "ready", "mode": settings.mode}

@app.get("/metrics")
async def metrics(request: Request):
    authorize(request)
    lines = ["# TYPE gateway_decisions_total counter"]
    lines.extend(f'gateway_decisions_total{{decision="{k}"}} {v}' for k, v in app.state.counts.items())
    return PlainTextResponse("\n".join(lines) + "\n")

def invoke_vertex(prompt: str) -> tuple[str, dict]:
    from google.auth.transport.requests import AuthorizedSession
    location = settings.gcp_location
    host = "aiplatform.googleapis.com" if location == "global" else f"{location}-aiplatform.googleapis.com"
    endpoint = f"https://{host}/v1/projects/{settings.gcp_project}/locations/{location}/publishers/google/models/{settings.vertex_model}:generateContent"
    with AuthorizedSession(app.state.credentials) as session:
        response = session.post(endpoint, json={
            "systemInstruction": {"parts": [{"text": SYSTEM_POLICY}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": settings.max_output_tokens, "temperature": 0.2}
        }, timeout=20)
        response.raise_for_status()
        data = response.json()
    candidates = data.get("candidates", [])
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    usage = data.get("usageMetadata", {})
    return "".join(part.get("text", "") for part in parts), {
        "input_tokens": usage.get("promptTokenCount"),
        "output_tokens": usage.get("candidatesTokenCount")
    }

@app.post("/v1/query", openapi_extra={"requestBody": {"required": True, "content": {"application/json": {"schema": QueryRequest.model_json_schema()}}}})
async def query(request: Request):
    authorize(request)
    start = time.perf_counter()
    req_id = request.state.request_id
    def finish(status, **fields):
        app.state.counts[status] += 1
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        logger.info(json.dumps({"event":"policy_decision", "request_id":req_id, "decision":status,
                                "mode":settings.mode, "policy_version":POLICY_VERSION, "latency_ms":elapsed}))
        return {"request_id": req_id, "status": status, "mode": settings.mode,
                "policy_version": POLICY_VERSION, "processing_time_ms": elapsed, **fields}
    if not app.state.budget.admit(time.monotonic()):
        return JSONResponse(finish("limited", error="Local request budget exceeded"), 429)
    if "application/json" not in request.headers.get("content-type", "").lower():
        raise HTTPException(415, "JSON required")
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > MAX_BODY_BYTES:
            raise HTTPException(413, "Request too large")
        chunks.extend(chunk)
    try:
        body = QueryRequest.model_validate_json(bytes(chunks))
    except ValueError:
        raise HTTPException(422, "Invalid request. Provide only a valid prompt.")
    result = app.state.guard.screen_input(body.prompt)
    if not result.allowed:
        return finish("blocked", rule=result.primary_violation.rule, response=None, model_called=False)
    prompt = result.sanitized_text
    if app.state.concurrent.locked():
        return JSONResponse(finish("limited", error="Concurrency limit reached", model_called=False), 429)
    try:
        async with app.state.concurrent:
            if settings.mode == "demo":
                raw = f"[SYNTHETIC DEMO — no model call] {prompt}"
                usage = {"input_tokens": None, "output_tokens": None}
            else:
                raw, usage = await asyncio.to_thread(invoke_vertex, prompt)
        safe = app.state.guard.sanitize_output(raw, req_id)
        if not safe:
            return finish("blocked", rule="empty-provider-response", model_called=settings.mode=="vertex")
        changed = prompt != body.prompt or safe != raw
        return finish("redacted" if changed else "allowed", response=safe, usage=usage,
                      model_called=settings.mode == "vertex")
    except Exception:
        # Provider exception details can include payloads; never log them.
        return JSONResponse(finish("error", error="Model unavailable; no demo fallback"), 502)
