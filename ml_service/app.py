import random
import time
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field


ModelType = Literal["logreg", "random_forest", "gradient_boosting"]
Gender = Literal["female", "male", "unknown"]


app = FastAPI(title="ML Service", version="1.0.0")

REQUESTS = Counter(
    "ml_requests_total",
    "Total ML API requests",
    ["method", "endpoint", "http_status", "model_type", "gender"],
)
ERRORS = Counter(
    "ml_errors_total",
    "Total failed ML API requests",
    ["method", "endpoint", "http_status", "model_type", "gender"],
)
HANDLE_LATENCY = Histogram(
    "ml_handle_latency_seconds",
    "HTTP handler latency in seconds",
    ["endpoint", "model_type", "gender"],
    buckets=(0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.25, 0.5, 0.75, 1, 2, 5),
)
INFERENCE_LATENCY = Histogram(
    "ml_inference_latency_seconds",
    "Model inference latency in seconds",
    ["model_type", "gender"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.25, 0.5, 1, 2),
)
PROBABILITY = Histogram(
    "ml_prediction_probability",
    "Predicted positive class probability",
    ["model_type", "gender"],
    buckets=(0.05, 0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9, 0.95, 1),
)
RPM = Gauge(
    "ml_last_request_info",
    "Last seen request label sample; keeps dashboard variables populated",
    ["model_type", "gender"],
)


class PredictRequest(BaseModel):
    model_type: ModelType = Field(alias="ModelType")
    gender: Gender = Field(alias="Gender")
    age: int = Field(default=35, ge=0, le=120)
    income: float = Field(default=50000, ge=0)
    score: float = Field(default=0.5, ge=0, le=1)


class PredictResponse(BaseModel):
    model_type: ModelType
    gender: Gender
    probability: float
    decision: bool
    inference_ms: float


@app.middleware("http")
async def collect_http_metrics(request: Request, call_next):
    start = time.perf_counter()
    model_type = "unknown"
    gender = "unknown"
    status = "500"
    endpoint = request.url.path

    try:
        response = await call_next(request)
        status = str(response.status_code)
        return response
    except Exception:
        status = "500"
        raise
    finally:
        if endpoint == "/predict" and request.method == "POST":
            model_type = request.headers.get("x-model-type", model_type)
            gender = request.headers.get("x-gender", gender)
        elapsed = time.perf_counter() - start
        REQUESTS.labels(request.method, endpoint, status, model_type, gender).inc()
        HANDLE_LATENCY.labels(endpoint, model_type, gender).observe(elapsed)
        if status.startswith(("4", "5")):
            ERRORS.labels(request.method, endpoint, status, model_type, gender).inc()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest):
    model_type = payload.model_type
    gender = payload.gender
    RPM.labels(model_type, gender).set(time.time())

    start = time.perf_counter()
    base_latency = {
        "logreg": 0.025,
        "random_forest": 0.07,
        "gradient_boosting": 0.12,
    }[model_type]
    time.sleep(random.uniform(base_latency * 0.6, base_latency * 1.9))

    if random.random() < 0.035:
        raise HTTPException(status_code=503, detail="temporary inference overload")

    model_bias = {
        "logreg": -0.15,
        "random_forest": 0.03,
        "gradient_boosting": 0.12,
    }[model_type]
    gender_bias = {
        "female": 0.04,
        "male": -0.02,
        "unknown": -0.06,
    }[gender]
    raw_score = 0.25 + payload.score * 0.45 + min(payload.income / 250000, 0.2) + model_bias + gender_bias
    probability = max(0.01, min(0.99, raw_score + random.uniform(-0.08, 0.08)))
    inference_elapsed = time.perf_counter() - start

    INFERENCE_LATENCY.labels(model_type, gender).observe(inference_elapsed)
    PROBABILITY.labels(model_type, gender).observe(probability)

    return PredictResponse(
        model_type=model_type,
        gender=gender,
        probability=round(probability, 4),
        decision=probability >= 0.5,
        inference_ms=round(inference_elapsed * 1000, 2),
    )


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
