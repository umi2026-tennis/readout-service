import logging

import anthropic
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator

from readout_service.db import save_analyze_request
from readout_service.protect import check_api_key, limit_summaries
from readout_service.stats import ab_test
from readout_service.summarize import build_prompt

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="readout-service")

# One shared async client. It reads ANTHROPIC_API_KEY from the environment.
claude = anthropic.AsyncAnthropic(timeout=30.0, max_retries=1)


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


class SummaryResponse(BaseModel):
    summary: str


def run_ab_test(req: ABTestRequest):
    return ab_test(
        control=(req.control_conversions, req.control_visitors),
        treatment=(req.treatment_conversions, req.treatment_visitors),
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze", response_model=ABTestResponse, dependencies=[Depends(check_api_key)])
def analyze(req: ABTestRequest):
    logger.info("analyze called: %s", req)
    result = run_ab_test(req)
    save_analyze_request(req, result)
    return result




@app.post(
    "/summarize",
    response_model=SummaryResponse,
    dependencies=[Depends(check_api_key), Depends(limit_summaries)],
)
async def summarize_endpoint(req: ABTestRequest):
    logger.info("summarize called: %s", req)
    result = run_ab_test(req)
    try:
        response = await claude.messages.create(
            model="claude-haiku-5-5",
            max_tokens=16000,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": build_prompt(result)}],
        )
    except anthropic.APIError as e:
        logger.error("Claude call failed: %s", e)
        raise HTTPException(status_code=502, detail="Could not get a summary from Claude. Try again later.")

    if response.stop_reason == "refusal":
        return {"summary": "Claude declined to write this readout."}
    text = "".join(block.text for block in response.content if block.type == "text")
    return {"summary": text}