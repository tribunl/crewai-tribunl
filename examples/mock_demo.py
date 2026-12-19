"""Offline demo with a mock client. No network, no spend."""

from tribunl import Verdict

from crewai_tribunl import TribunlCore, tribunl_guardrail, tribunl_tools


class MockClient:
    def precedent(self, **kwargs):
        return {"denominator": {"searched": 584, "matched": 98,
                                "complete": 0, "reject": 98},
                "results": [{"id": "v1", "rubric": "core",
                             "outcome": "reject",
                             "checks": [{"id": "claims-cited",
                                         "result": "fail"}],
                             "reason_excerpt": "Header claim, no citation.",
                             "judged_at": "2026-12-16",
                             "receipt_url": "https://thetribunl.com/"}]}

    def evaluate(self, brief, deliverable, **kwargs):
        return Verdict(
            verdict="reject", summary="reject: uncited header claim",
            data={"rootStatus": "published"}, leaf="0xabc",
            job_id="job-1", task_id="task-1", rubric_version="core@1",
            receipt_url="https://thetribunl.com/",
            evidence_bundle={"checks": [{"id": "claims-cited",
                                         "result": "fail"}]})

    def reputation(self, agent_id):
        return {"agent_id": agent_id, "verdicts": 12}


class Output:
    description = "Write a cited brief."
    raw = "Draft with an uncited header claim."


core = TribunlCore(client=MockClient(), max_verdicts_per_run=3)
precedent_tool = tribunl_tools(core=core)[0]
print(precedent_tool.run(checklist="core", failure_type="claims-cited"))

guardrail = tribunl_guardrail(core=core, checklist="core",
                              job_value_usd=100)
ok, feedback = guardrail(Output())
print("guardrail passed:", ok)
print(feedback)
