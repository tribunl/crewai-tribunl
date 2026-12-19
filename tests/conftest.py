import pytest
from tribunl import PaymentRequired, Verdict


class FakeClient:
    def __init__(self, verdict="complete"):
        self.verdict = verdict
        self.evaluate_calls = 0
        self.precedent_calls = 0

    def precedent(self, **kwargs):
        self.precedent_calls += 1
        return {
            "denominator": {"searched": 584, "matched": 98,
                            "complete": 0, "reject": 98},
            "results": [{
                "id": "v1", "rubric": "core", "outcome": "reject",
                "checks": [{"id": "claims-cited", "result": "fail"}],
                "reason_excerpt": "Header claim had no citation.",
                "judged_at": "2026-12-16",
                "receipt_url": "https://thetribunl.com/verdicts/v1",
            }],
        }

    def evaluate(self, brief, deliverable, **kwargs):
        self.evaluate_calls += 1
        if self.verdict == "payment_required":
            return PaymentRequired(
                checkout_url="https://checkout.example/pay",
                task_id="task-1", price="$2.00", client=self)
        if self.verdict == "error":
            raise RuntimeError("bridge down")
        return Verdict(
            verdict=self.verdict,
            summary=f"{self.verdict}: checked against core",
            data={"rootStatus": "published", "priceChargedUsd": 2.0},
            leaf="0xabc", job_id="job-1", task_id="task-1",
            rubric_version="core@1",
            receipt_url="https://thetribunl.com/verdicts/task-1",
            evidence_bundle={"checks": [
                {"id": "claims-cited",
                 "result": "pass" if self.verdict == "complete" else "fail"},
            ]})

    def reputation(self, agent_id):
        return {"agent_id": agent_id, "verdicts": 12, "complete": 5,
                "reject": 7}


class FakeOutput:
    def __init__(self, raw="Draft with cited claims.",
                 description="Write a cited brief."):
        self.raw = raw
        self.description = description


@pytest.fixture
def fake_client():
    return FakeClient()


@pytest.fixture
def fake_output():
    return FakeOutput()
