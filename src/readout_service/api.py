import logging
from fastapi import FastAPI
from pydantic import BaseModel, Field, model_validator
from readout_service.stats import ab_test

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="readout-service")


class ABTestRequest(BaseModel):
    control_conversions: int = Field(ge=0)
    control_visitors: int = Field(gt=0)
    treatment_conversions: int = Field(ge=0)
    treatment_visitors: int = Field(gt=0)

    @model_validator(mode="after")
    def conversions_not_more_than_visitors(self):
        if self.control_conversions > self.control_visitors:
            raise ValueError("control_conversions cannot be more than control_visitors")
        if self.treatment_conversions > self.treatment_visitors:
            raise ValueError("treatment_conversions cannot be more than treatment_visitors")
        return self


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
    logger.info("analyze called: %s", req)
    return run_ab_test(req)