"""Machine-readable experimental outcome classification (Phase 0.1)."""

from __future__ import annotations

from enum import Enum
from typing import Any


class OutcomeClass(str, Enum):
    PROCESS_COMPLETED = "process_completed"
    CANDIDATE_GENERATION_SUCCESS = "candidate_generation_success"
    CANDIDATE_GENERATION_FAILURE = "candidate_generation_failure"
    SYNTAX_VALIDATION_SUCCESS = "syntax_validation_success"
    SYNTAX_VALIDATION_FAILURE = "syntax_validation_failure"
    ISOLATION_UNAVAILABLE = "isolation_unavailable"
    EXECUTION_SUCCESS = "execution_success"
    EXECUTION_FAILURE = "execution_failure"
    EVALUATION_SUCCESS = "evaluation_success"
    EVALUATION_FAILURE = "evaluation_failure"
    ACCEPTANCE_ACCEPT = "acceptance_accept"
    ACCEPTANCE_REJECT = "acceptance_reject"
    INCUMBENT_RETAINED = "incumbent_retained"
    IMPROVEMENT_YES = "improvement_yes"
    IMPROVEMENT_NO = "improvement_no"
    EXPERIMENT_PASS = "experiment_pass"
    EXPERIMENT_FAIL = "experiment_fail"


def classify_experiment(
    *,
    process_completed: bool,
    candidates_generated: int,
    candidates_syntax_ok: int,
    candidates_executed_ok: int,
    candidates_evaluated_ok: int,
    accepted: bool,
    improved: bool,
    isolation_available: bool,
    untrusted_attempted: bool,
) -> dict[str, Any]:
    """Return explicit outcome flags. process_completed alone never implies PASS."""
    flags: list[str] = []
    if process_completed:
        flags.append(OutcomeClass.PROCESS_COMPLETED.value)
    if candidates_generated > 0:
        flags.append(OutcomeClass.CANDIDATE_GENERATION_SUCCESS.value)
    else:
        flags.append(OutcomeClass.CANDIDATE_GENERATION_FAILURE.value)
    if candidates_syntax_ok > 0:
        flags.append(OutcomeClass.SYNTAX_VALIDATION_SUCCESS.value)
    elif candidates_generated > 0:
        flags.append(OutcomeClass.SYNTAX_VALIDATION_FAILURE.value)
    if untrusted_attempted and not isolation_available:
        flags.append(OutcomeClass.ISOLATION_UNAVAILABLE.value)
    if candidates_executed_ok > 0:
        flags.append(OutcomeClass.EXECUTION_SUCCESS.value)
    elif candidates_syntax_ok > 0:
        flags.append(OutcomeClass.EXECUTION_FAILURE.value)
    if candidates_evaluated_ok > 0:
        flags.append(OutcomeClass.EVALUATION_SUCCESS.value)
    elif candidates_executed_ok > 0:
        flags.append(OutcomeClass.EVALUATION_FAILURE.value)
    if accepted:
        flags.append(OutcomeClass.ACCEPTANCE_ACCEPT.value)
    else:
        flags.append(OutcomeClass.ACCEPTANCE_REJECT.value)
        flags.append(OutcomeClass.INCUMBENT_RETAINED.value)
    flags.append(
        OutcomeClass.IMPROVEMENT_YES.value if improved else OutcomeClass.IMPROVEMENT_NO.value
    )

    # Integration feasibility for Phase 0.1: at least one valid generated candidate evaluated.
    experiment_pass = (
        process_completed
        and candidates_generated > 0
        and candidates_evaluated_ok > 0
        and (isolation_available or not untrusted_attempted)
    )
    flags.append(
        OutcomeClass.EXPERIMENT_PASS.value if experiment_pass else OutcomeClass.EXPERIMENT_FAIL.value
    )
    return {
        "outcome_flags": flags,
        "experiment_pass": experiment_pass,
        "note": "process_completed does not imply experiment_pass",
        "counts": {
            "candidates_generated": candidates_generated,
            "candidates_syntax_ok": candidates_syntax_ok,
            "candidates_executed_ok": candidates_executed_ok,
            "candidates_evaluated_ok": candidates_evaluated_ok,
        },
    }
