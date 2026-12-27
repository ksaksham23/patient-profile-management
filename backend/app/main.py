import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .config import ALLOWED_ORIGINS
from .database import engine
from .routers import accounts, patients, stats

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("patients.api")

app = FastAPI(title="Patient Profile Management API", version="1.0.0")
app.include_router(accounts.router)
app.include_router(patients.router)
app.include_router(stats.router)


@app.middleware("http")
async def log_request(request: Request, call_next):
    """Log each request with an ID the client also receives, so the two can be matched.

    The query string is left out because searches contain patient names.
    """
    request_id = uuid.uuid4().hex[:12]
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["Cache-Control"] = "no-store"
        return response
    finally:
        elapsed = (time.perf_counter() - started) * 1000
        log.info(
            "request_id=%s method=%s path=%s status=%s ms=%.0f",
            request_id, request.method, request.url.path, status, elapsed,
        )  # fmt: skip


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Request-ID"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError):
    """Name each invalid field. The default handler would echo the input, passwords included."""
    detail = [
        {
            "field": str(item["loc"][-1]),
            "message": item["msg"].removeprefix("Value error, "),
        }
        for item in error.errors()
    ]
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/health", tags=["health"])
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        log.error("health check could not reach the database")
        return JSONResponse({"status": "degraded", "database": "unreachable"}, status_code=503)
    return {"status": "ok", "database": "ok"}
