"""FastAPI app: GET /health, POST /predict.

Run locally from assignment-5/:  .venv\\Scripts\\python -m uvicorn app.main:app --port 8000
No auth: read-only, public data, no user accounts (A5 exclusion). Not for exposure beyond localhost/container.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import settings
from .lots import LotStore
from .model import Predictor
from .schemas import ErrorResponse, PredictRequest, PredictResponse
from .service import PredictError, PredictService

log = logging.getLogger("a5")


def _error(status: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status,
                        content={"error": {"code": code, "message": message, "details": details or {}}})


def build_service() -> PredictService:
    return PredictService(LotStore.load(settings.lots_path()),
                          Predictor.load(settings.model_path(), settings.metadata_path()))


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail at startup (not on the first request) if the model or imported data is missing or tampered with.
    if not hasattr(app.state, "service"):
        app.state.service = build_service()
    yield


def create_app(service: PredictService | None = None) -> FastAPI:
    app = FastAPI(title="Queens above-median sale predictor (A5)", version="1.0.0", lifespan=lifespan)
    if service is not None:
        app.state.service = service

    def get_service(request: Request) -> PredictService:
        return request.app.state.service

    @app.exception_handler(PredictError)
    async def _predict_error(_: Request, exc: PredictError):
        return _error(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        errs = exc.errors()
        first = errs[0] if errs else {"loc": ("body",), "msg": "invalid request"}
        field = str(first["loc"][-1]) if first.get("loc") else "body"
        msg = str(first["msg"]).removeprefix("Value error, ")
        code = f"invalid_{field}" if field in ("address", "sale_date") else "invalid_request"
        fields = [{"field": ".".join(str(p) for p in e["loc"][1:]) or "body",
                   "message": str(e["msg"]).removeprefix("Value error, ")} for e in errs]
        return _error(422, code, msg, {"fields": fields})

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception):
        log.exception("unhandled error")                       # full trace in the server log only
        return _error(500, "internal_error", "Unexpected server error; the request was not processed.")

    @app.get("/health")
    def health(svc: PredictService = Depends(get_service)) -> dict:
        return {"status": "ok", "model_version": svc.predictor.version,
                "pluto_versions": svc.lots.pluto_versions, "lots": svc.lots.n_lots}

    @app.post("/predict", response_model=PredictResponse,
              responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse},
                         422: {"model": ErrorResponse}})
    def predict(req: PredictRequest, svc: PredictService = Depends(get_service)) -> PredictResponse:
        p = svc.predict(req.address, req.sale_date)
        return PredictResponse(
            prob_above_median=round(p.prob, 4), above_median=p.above_median, threshold=p.threshold,
            bbl=p.bbl, matched_address=p.matched_address, zip=p.zipcode, sale_date=p.sale_date,
            model_version=p.model_version, pluto_version=p.pluto_version, warnings=p.warnings)

    return app


def __getattr__(name: str):
    # `uvicorn app.main:app` builds the real app lazily, so importing this module in tests needs no data.
    if name == "app":
        return create_app()
    raise AttributeError(name)
