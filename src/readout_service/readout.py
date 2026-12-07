import sys
from typing import Literal

import anthropic
import pandas as pd
from pydantic import BaseModel

from readout_service.stats import ab_test

REQUIRED_COLUMNS = ["metric", "role", "good_direction", "control_conversions",
                    "control_visitors", "treatment_conversions", "treatment_visitors"]


# ① The shape of the answer we want back from Claude
class MetricNote(BaseModel):
    metric: str
    explanation: str


class ReadoutReport(BaseModel):
    headline: str
    decision: Literal["ship", "iterate", "stop"]
    metric_notes: list[MetricNote]
    risks: list[str]
    next_steps: list[str]


# ② Read the CSV and compute the statistics in Python, not in Claude
def verdict(result, good_direction):
    """Label one metric: win / loss / flat. Code decides this, not the model."""
    if result["p_value"] >= 0.05:
        return "flat"
    went_up = result["treatment_rate"] > result["control_rate"]
    improved = went_up if good_direction == "up" else not went_up
    return "win" if improved else "loss"


def analyze_csv(csv_file):
    df = pd.read_csv(csv_file)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing columns: {missing}")
    rows = []
    for row in df.to_dict("records"):
        result = ab_test(
            control=(row["control_conversions"], row["control_visitors"]),
            treatment=(row["treatment_conversions"], row["treatment_visitors"]),
        )
        rows.append({"metric": row["metric"], "role": row["role"],
                     **result, "verdict": verdict(result, row["good_direction"])})
    return rows


# ③ The prompt: role, rules, one example, then the data
SYSTEM_PROMPT = """You are a senior data scientist writing an experiment readout for a product team.

Rules:
- Use the verdict field as given. Never recompute statistics.
- decision is "ship" only if the primary metric is a win and no guardrail is a loss.
- decision is "stop" if the primary metric is a loss. Otherwise it is "iterate".
- Write one metric_note per metric, in plain English, with the lift as a percentage.
- Keep the headline under 20 words.

Example of a good metric_note:
{"metric": "signup_rate", "explanation": "Signups rose from 10.0% to 10.8% (+8% relative, p=0.01): a clear win."}"""


def write_readout(rows):
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    response = client.messages.parse(
        model="claude-haiku-5-5",
        max_tokens=16000,
        output_config={"effort": "low"},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Experiment results:\n{rows}"}],
        output_format=ReadoutReport,
    )
    return response.parsed_output


# ④ Check Claude's work with code (Week 7, W part 1)
def expected_decision(rows):
    """Apply the decision rules in code, so we can check Claude's decision."""
    primary = [r for r in rows if r["role"] == "primary"]
    guardrail_loss = any(r["role"] == "guardrail" and r["verdict"] == "loss" for r in rows)
    if any(r["verdict"] == "loss" for r in primary):
        return "stop"
    if primary and all(r["verdict"] == "win" for r in primary) and not guardrail_loss:
        return "ship"
    return "iterate"


def check_report(report, rows):
    """Return a list of problems with Claude's report (empty list = all good)."""
    problems = []
    noted = {note.metric for note in report.metric_notes}
    for r in rows:
        if r["metric"] not in noted:
            problems.append(f"no note for metric {r['metric']}")
    rule_decision = expected_decision(rows)
    if report.decision != rule_decision:
        problems.append(f"Claude said {report.decision}, the rules say {rule_decision}")
    return problems


def main():
    rows = analyze_csv(sys.argv[1])
    report = write_readout(rows)
    print(report.model_dump_json(indent=2))
    print("problems:", check_report(report, rows))


if __name__ == "__main__":
    main()
    