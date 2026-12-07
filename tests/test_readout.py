from readout_service.readout import MetricNote, ReadoutReport, check_report, expected_decision


def row(metric, role, verdict):
    return {"metric": metric, "role": role, "verdict": verdict}


def test_primary_win_and_safe_guardrails_means_ship():
    rows = [row("conv", "primary", "win"), row("unsub", "guardrail", "flat")]
    assert expected_decision(rows) == "ship"


def test_guardrail_loss_blocks_ship():
    rows = [row("conv", "primary", "win"), row("unsub", "guardrail", "loss")]
    assert expected_decision(rows) == "iterate"


def test_primary_loss_means_stop():
    rows = [row("conv", "primary", "loss")]
    assert expected_decision(rows) == "stop"


def test_check_report_finds_missing_note_and_wrong_decision():
    rows = [row("conv", "primary", "win"), row("unsub", "guardrail", "loss")]
    report = ReadoutReport(
        headline="Ship it",
        decision="ship",
        metric_notes=[MetricNote(metric="conv", explanation="up")],
        risks=[],
        next_steps=[],
    )
    problems = check_report(report, rows)
    assert len(problems) == 2