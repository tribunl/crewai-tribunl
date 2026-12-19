"""Tribunl adapter for CrewAI.

Precedent check before submit. Verdict before pay. Inside CrewAI.
Implements the Tribunl framework adapter shared spec v0.1.
"""

from ._core import BudgetExceededError, TribunlCore
from .guardrail import TribunlGuardrail, tribunl_guardrail
from .tools import (TribunlEvaluateTool, TribunlPrecedentTool,
                    TribunlReputationTool, tribunl_tools)

__version__ = "0.1.0"
SPEC_VERSION = "0.1"

__all__ = [
    "BudgetExceededError",
    "TribunlCore",
    "TribunlEvaluateTool",
    "TribunlGuardrail",
    "TribunlPrecedentTool",
    "TribunlReputationTool",
    "tribunl_guardrail",
    "tribunl_tools",
    "__version__",
    "SPEC_VERSION",
]
