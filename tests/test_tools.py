import asyncio
import json

import pytest
from tribunl import AuthenticationError

from crewai_tribunl import (BudgetExceededError, TribunlCore,
                            tribunl_tools)
from tests.conftest import FakeClient


def core_for(verdict="complete", **kwargs):
    client = FakeClient(verdict=verdict)
    return TribunlCore(client=client, **kwargs), client


def test_tool_names_and_no_api_key_in_schema(fake_client):
    tools = tribunl_tools(core=TribunlCore(client=fake_client))
    assert [t.name for t in tools] == [
        "tribunl_precedent_check", "tribunl_evaluate",
        "tribunl_reputation"]
    for tool in tools:
        schema = tool.args_schema.model_json_schema()
        assert "api_key" not in schema.get("properties", {})


def test_precedent_normalization_with_denominator(fake_client):
    tool = tribunl_tools(core=TribunlCore(client=fake_client))[0]
    result = json.loads(tool.run(checklist="core",
                                 failure_type="claims-cited"))
    assert result["denominator"]["searched"] == 584
    assert result["results"][0]["failed_checks"] == ["claims-cited"]
    assert "evidence" in result["what_to_avoid"]


def test_evaluate_complete_releases():
    core, _ = core_for("complete")
    tool = tribunl_tools(core=core)[1]
    result = json.loads(tool.run(brief="b", deliverable="d",
                                 job_value_usd=100, checklist="core"))
    assert result["verdict"] == "complete"
    assert result["decision"] == "release"
    assert result["receipt_url"].startswith("https://thetribunl.com/")


def test_evaluate_reject_holds():
    core, _ = core_for("reject")
    result = core.evaluate("b", "d", job_value_usd=100, checklist="core")
    assert result["decision"] == "hold"
    assert result["failed_checks"] == ["claims-cited"]


def test_payment_required_holds_with_checkout():
    core, _ = core_for("payment_required")
    result = core.evaluate("b", "d", job_value_usd=100, checklist="core")
    assert result["status"] == "payment_required"
    assert result["decision"] == "hold"
    assert result["checkout_url"] == "https://checkout.example/pay"
    assert result["task_id"] == "task-1"


def test_dedupe_no_recharge():
    core, client = core_for("complete")
    first = core.evaluate("b", "d", job_value_usd=100, checklist="core")
    second = core.evaluate("b", "d", job_value_usd=100, checklist="core")
    assert client.evaluate_calls == 1
    assert second["cached"] is True
    assert first["verdict_id"] == second["verdict_id"]


def test_budget_blocks_before_call():
    core, client = core_for("complete", max_verdicts_per_run=1)
    core.evaluate("b", "d1", job_value_usd=100, checklist="core")
    with pytest.raises(BudgetExceededError):
        core.evaluate("b", "d2", job_value_usd=100, checklist="core")
    assert client.evaluate_calls == 1


def test_price_cap_blocks_before_call():
    core, client = core_for("complete", max_price_usd=1.0)
    with pytest.raises(BudgetExceededError):
        core.evaluate("b", "d", job_value_usd=100, checklist="core")
    assert client.evaluate_calls == 0


def test_auth_error_surfaces():
    class AuthClient(FakeClient):
        def evaluate(self, *args, **kwargs):
            raise AuthenticationError("bad key")

    core = TribunlCore(client=AuthClient())
    with pytest.raises(AuthenticationError):
        core.evaluate("b", "d", job_value_usd=100, checklist="core")


def test_reputation_badge_url(fake_client):
    tool = tribunl_tools(core=TribunlCore(client=fake_client))[2]
    result = json.loads(tool.run(agent_id="trib-agents"))
    assert result["badge_url"].endswith("/trib-agents.svg")
    assert result["badge_generator_url"] == "https://thetribunl.com/badge/"


def test_async_evaluate():
    core, _ = core_for("complete")
    tool = tribunl_tools(core=core)[1]
    result = json.loads(asyncio.run(tool.arun(
        brief="b", deliverable="d", job_value_usd=100, checklist="core")))
    assert result["decision"] == "release"
