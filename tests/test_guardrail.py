from crewai_tribunl import TribunlCore, tribunl_guardrail
from tests.conftest import FakeClient, FakeOutput


def guardrail_for(verdict="complete", **kwargs):
    client = FakeClient(verdict=verdict)
    core = TribunlCore(client=client, **kwargs.pop("core_kwargs", {}))
    return tribunl_guardrail(core=core, checklist="core",
                             job_value_usd=100, **kwargs), client


def test_complete_passes_output_through(fake_output):
    guardrail, _ = guardrail_for("complete")
    ok, result = guardrail(fake_output)
    assert ok is True
    assert result is fake_output
    assert guardrail.last_receipt["decision"] == "release"


def test_reject_returns_reasoning_for_retry(fake_output):
    guardrail, _ = guardrail_for("reject")
    ok, feedback = guardrail(fake_output)
    assert ok is False
    assert "claims-cited" in feedback
    assert "reject" in feedback
    assert "Do not proceed" in feedback


def test_payment_required_fails_closed(fake_output):
    guardrail, _ = guardrail_for("payment_required")
    ok, feedback = guardrail(fake_output)
    assert ok is False
    assert "payment required" in feedback
    assert "checkout.example" in feedback


def test_error_fails_closed(fake_output):
    guardrail, _ = guardrail_for("error")
    ok, feedback = guardrail(fake_output)
    assert ok is False
    assert "hold" in feedback
    assert guardrail.last_receipt["decision"] == "hold"


def test_budget_exceeded_fails_closed(fake_output):
    guardrail, client = guardrail_for(
        "reject", core_kwargs={"max_verdicts_per_run": 1})
    first_ok, _ = guardrail(fake_output)
    assert first_ok is False
    assert client.evaluate_calls == 1
    # Different deliverable, budget spent: no second call, still hold.
    ok, feedback = guardrail(FakeOutput(raw="Different draft."))
    assert ok is False
    assert "budget" in feedback
    assert client.evaluate_calls == 1


def test_missing_brief_fails_closed_without_call():
    guardrail, client = guardrail_for("complete")
    ok, feedback = guardrail(FakeOutput(description=""))
    assert ok is False
    assert "missing" in feedback
    assert client.evaluate_calls == 0


def test_task_accepts_guardrail(fake_output):
    from crewai import Agent, Task

    guardrail, _ = guardrail_for("complete")
    agent = Agent(role="Writer", goal="Write", backstory="Careful")
    task = Task(description="Write a cited brief.",
                expected_output="Cited brief", agent=agent,
                guardrail=guardrail, guardrail_max_retries=1)
    assert task.guardrail_max_retries == 1
