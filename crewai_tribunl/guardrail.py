"""CrewAI Task guardrail backed by a Tribunl verdict.

Complete passes the task output through unchanged. Reject returns
(False, judge reasoning) so the crew retries with the failure named.
Payment required, budget exceeded, and any error also return False.
Fail closed: nothing downstream, and no payment task, sees the work
until a complete verdict lands.

Retry spend is first-class. Each retry that re-evaluates costs a
verdict, so set guardrail_max_retries=1 on the Task and keep the
per-run verdict budget in adapter config.
"""

import json
from typing import Any, Callable, Optional, Tuple

from ._core import BudgetExceededError, TribunlCore


class TribunlGuardrail:
    """Callable guardrail. last_receipt holds the latest verdict."""

    def __init__(self, core: TribunlCore,
                 brief: Optional[str] = None,
                 checklist: Optional[str] = "core",
                 job_value_usd: float = 100,
                 job_type: Optional[str] = None,
                 sources: Optional[list] = None,
                 extract: Optional[Callable[[Any], tuple]] = None) -> None:
        self.core = core
        self.brief = brief
        self.checklist = checklist
        self.job_value_usd = job_value_usd
        self.job_type = job_type
        self.sources = sources
        self.extract = extract
        self.last_receipt: Optional[dict] = None

    def _brief_and_deliverable(self, output: Any) -> tuple:
        if self.extract is not None:
            brief, deliverable = self.extract(output)
            return brief, deliverable
        brief = self.brief or getattr(output, "description", None) or ""
        deliverable = getattr(output, "raw", None)
        if deliverable is None:
            deliverable = str(output)
        return brief, deliverable

    def __call__(self, output: Any) -> Tuple[bool, Any]:
        try:
            brief, deliverable = self._brief_and_deliverable(output)
            if not brief or not deliverable:
                self.last_receipt = {
                    "decision": "hold",
                    "error": "missing brief or deliverable"}
                return (False,
                        "Tribunl guardrail hold: brief or deliverable "
                        "is missing, so nothing was judged. Provide "
                        "both and retry. Do not proceed downstream.")
            receipt = self.core.evaluate(
                brief, deliverable, job_value_usd=self.job_value_usd,
                checklist=self.checklist, job_type=self.job_type,
                sources=self.sources)
        except BudgetExceededError as exc:
            self.last_receipt = {"decision": "hold", "error": str(exc)}
            return (False,
                    f"Tribunl guardrail hold: {exc} Do not proceed "
                    "downstream or to payment.")
        except Exception as exc:  # fail closed on any error
            self.last_receipt = {
                "decision": "hold",
                "error": f"{type(exc).__name__}: {exc}"}
            return (False,
                    "Tribunl guardrail hold: judging failed with "
                    f"{type(exc).__name__}. Nothing was approved. "
                    "Do not proceed downstream or to payment. "
                    "Fix the cause, then retry.")
        self.last_receipt = receipt
        if receipt.get("verdict") == "complete":
            return (True, output)
        if receipt.get("status") == "payment_required":
            return (False,
                    "Tribunl guardrail hold: payment required before "
                    "judging. Nothing has been judged or approved. "
                    f"Pay at {receipt.get('checkout_url')}, then "
                    "resume the same task. Do not proceed downstream "
                    "or release payment. Receipt: "
                    + json.dumps(receipt, default=str))
        failed = ", ".join(receipt.get("failed_checks") or []) or "none listed"
        return (False,
                "Tribunl verdict: reject. Fix the work and retry. "
                f"Failed checks: {failed}. "
                f"Judge reasoning: {receipt.get('reasoning')} "
                f"Receipt: {receipt.get('receipt_url')} "
                "Do not proceed downstream or release payment until "
                "a complete verdict lands.")


def tribunl_guardrail(brief: Optional[str] = None,
                      checklist: Optional[str] = "core",
                      job_value_usd: float = 100,
                      job_type: Optional[str] = None,
                      sources: Optional[list] = None,
                      extract: Optional[Callable[[Any], tuple]] = None,
                      core: Optional[TribunlCore] = None,
                      api_key: Optional[str] = None,
                      base_url: Optional[str] = None,
                      max_verdicts_per_run: int = 3,
                      max_price_usd: Optional[float] = None
                      ) -> TribunlGuardrail:
    """Build a CrewAI Task guardrail.

    Use with guardrail_max_retries=1 on the Task. The brief defaults
    to the task description from TaskOutput when not given here.
    """
    shared = core or TribunlCore(
        api_key=api_key, base_url=base_url,
        max_verdicts_per_run=max_verdicts_per_run,
        max_price_usd=max_price_usd)
    return TribunlGuardrail(
        shared, brief=brief, checklist=checklist,
        job_value_usd=job_value_usd, job_type=job_type,
        sources=sources, extract=extract)
