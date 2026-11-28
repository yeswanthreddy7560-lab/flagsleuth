"""Optional LLM assistance around the deterministic investigation engine."""

from app.agent.llm import LLMError, complete_json
from app.agent.planner import (
    build_plan,
    choose_remediation,
    finalize_plan,
    flag_risk,
    mark_plan_failed,
)
from app.agent.reporter import build_report

__all__ = [
    "LLMError",
    "build_plan",
    "build_report",
    "choose_remediation",
    "complete_json",
    "finalize_plan",
    "flag_risk",
    "mark_plan_failed",
]
