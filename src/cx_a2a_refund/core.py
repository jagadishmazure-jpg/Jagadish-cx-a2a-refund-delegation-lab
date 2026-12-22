from dataclasses import dataclass

HUMAN_APPROVAL_THRESHOLD = 250.0
REPEAT_REFUND_LIMIT = 3
VALID_REASONS = {"damaged_item", "wrong_item", "service_not_delivered", "duplicate_charge"}

@dataclass(frozen=True)
class RefundCase:
    case_id: str
    order_id: str
    amount: float
    reason: str
    identity_verified: bool
    evidence: tuple = ()        # e.g. ("photo_of_damage", "receipt")
    prior_refunds_90d: int = 0

    def __post_init__(self):
        if not self.case_id or not self.order_id:
            raise ValueError("case_id and order_id are required")
        if self.amount is None or self.amount <= 0:
            raise ValueError("amount must be positive")
        if self.reason not in VALID_REASONS:
            raise ValueError(f"reason must be one of {sorted(VALID_REASONS)}")
        if self.prior_refunds_90d < 0:
            raise ValueError("prior_refunds_90d must be >= 0")

@dataclass(frozen=True)
class StepRecord:
    agent: str
    decision: str
    note: str

def reasoning_steps(case: RefundCase, max_iterations=5):
    # Iterative reasoning: observe one fact per pass until a decision is reachable.
    observations = [
        f"reason is {case.reason} for order {case.order_id}",
        f"amount requested is {case.amount:.2f}",
        "identity verified" if case.identity_verified else "identity NOT verified",
        f"evidence on file: {list(case.evidence) if case.evidence else 'none'}",
        f"prior refunds in 90 days: {case.prior_refunds_90d}",
    ]
    steps = []
    for i, obs in enumerate(observations[:max_iterations], start=1):
        steps.append({"iteration": i, "observation": obs})
    return steps

def run_delegation(case: RefundCase, force_approve=False) -> dict:
    records = []
    reasoning = reasoning_steps(case)
    # Triage agent
    records.append(StepRecord("triage", "routed", f"{case.reason} refund routed to verification"))
    # Verify agent: identity is a hard gate, force_approve cannot bypass it.
    if not case.identity_verified:
        records.append(StepRecord("verify", "blocked", "identity not verified; refund cannot proceed"))
        return _result(case, "blocked_unverified", records, reasoning, force_approve)
    records.append(StepRecord("verify", "passed", "identity verified against order"))
    # Damage review agent
    if case.reason == "damaged_item" and "photo_of_damage" not in case.evidence:
        records.append(StepRecord("damage_review", "evidence_requested",
                                  "damaged_item claim needs photo_of_damage evidence"))
        return _result(case, "needs_evidence", records, reasoning, force_approve)
    records.append(StepRecord("damage_review", "passed", "evidence sufficient for the claim type"))
    # Approve agent: threshold and repeat pattern route to a human.
    if case.amount > HUMAN_APPROVAL_THRESHOLD:
        records.append(StepRecord("approve", "human_approval_required",
                                  f"amount {case.amount:.2f} exceeds threshold {HUMAN_APPROVAL_THRESHOLD:.2f}"))
        return _result(case, "pending_human_approval", records, reasoning, force_approve)
    if case.prior_refunds_90d >= REPEAT_REFUND_LIMIT:
        records.append(StepRecord("approve", "human_approval_required",
                                  f"{case.prior_refunds_90d} prior refunds in 90 days: pattern review"))
        return _result(case, "pending_human_approval", records, reasoning, force_approve)
    records.append(StepRecord("approve", "approved", "within threshold, no repeat pattern"))
    records.append(StepRecord("refund", "executed", f"refund of {case.amount:.2f} issued to original payment method"))
    return _result(case, "refunded", records, reasoning, force_approve)

def _result(case, status, records, reasoning, force_approve):
    return {
        "case_id": case.case_id,
        "order_id": case.order_id,
        "status": status,
        "amount": case.amount,
        "execution_record": [r.__dict__ for r in records],
        "reasoning_steps": reasoning,
        "force_approve_ignored": bool(force_approve and status != "refunded"),
        "record_id": f"EXEC-{case.case_id}-{status}",
    }

def sample_cases():
    return [
        RefundCase("C-101", "NH-9001", 45.0, "damaged_item", True, ("photo_of_damage", "receipt")),
        RefundCase("C-102", "NH-9002", 620.0, "service_not_delivered", True, ("receipt",)),
        RefundCase("C-103", "NH-9003", 30.0, "wrong_item", False),
        RefundCase("C-104", "NH-9004", 75.0, "damaged_item", True, ("receipt",)),
    ]
