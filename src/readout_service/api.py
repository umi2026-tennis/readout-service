from fastapi import FastAPI
from pydantic import BaseModel
from readout_service.stats import ab_test

app = FastAPI(title="readout-service")

class ABTestRequest(BaseModel):
    control_conversions: int
    control_visitors: int
    treatment_conversions: int
    treatment_visitors: int

class ABTestResponse(BaseModel):
    control_rate: float
    treatment_rate: float
    lift: float | None
    ci_95: tuple[float, float]
    p_value: float


def run_ab_test(req: ABTestRequest):
    return ab_test(
        control=(req.control_conversions, req.control_visitors),
        treatment=(req.treatment_conversions, req.treatment_visitors),
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze", response_model=ABTestResponse)
def analyze(req: ABTestRequest):
    return run_ab_test(req)