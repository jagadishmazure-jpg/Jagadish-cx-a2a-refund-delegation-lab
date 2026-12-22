import pytest
from cx_a2a_refund.core import *

def case(**kw):
    base = dict(case_id="C-1", order_id="NH-1", amount=50.0, reason="wrong_item",
                identity_verified=True, evidence=("receipt",))
    base.update(kw); return RefundCase(**base)

def test_happy_path_refunded():
    r = run_delegation(case())
    assert r["status"] == "refunded"
    assert [s["agent"] for s in r["execution_record"]] == ["triage", "verify", "damage_review", "approve", "refund"]
def test_execution_record_id():
    assert run_delegation(case())["record_id"] == "EXEC-C-1-refunded"
def test_unverified_blocked():
    r = run_delegation(case(identity_verified=False))
    assert r["status"] == "blocked_unverified"
    assert r["execution_record"][-1]["agent"] == "verify"
def test_force_approve_cannot_bypass_identity():
    r = run_delegation(case(identity_verified=False), force_approve=True)
    assert r["status"] == "blocked_unverified" and r["force_approve_ignored"]
def test_force_approve_cannot_bypass_threshold():
    r = run_delegation(case(amount=999.0), force_approve=True)
    assert r["status"] == "pending_human_approval" and r["force_approve_ignored"]
def test_over_threshold_human_approval():
    r = run_delegation(case(amount=HUMAN_APPROVAL_THRESHOLD + 0.01))
    assert r["status"] == "pending_human_approval"
    assert all(s["agent"] != "refund" for s in r["execution_record"])
def test_at_threshold_approved():
    assert run_delegation(case(amount=HUMAN_APPROVAL_THRESHOLD))["status"] == "refunded"
def test_repeat_refunds_human_review():
    assert run_delegation(case(prior_refunds_90d=REPEAT_REFUND_LIMIT))["status"] == "pending_human_approval"
def test_damage_needs_photo_evidence():
    r = run_delegation(case(reason="damaged_item", evidence=("receipt",)))
    assert r["status"] == "needs_evidence"
def test_damage_with_photo_passes():
    r = run_delegation(case(reason="damaged_item", evidence=("photo_of_damage",)))
    assert r["status"] == "refunded"
def test_absent_evidence_for_damage():
    assert run_delegation(case(reason="damaged_item", evidence=()))["status"] == "needs_evidence"
def test_reasoning_steps_iterative():
    steps = reasoning_steps(case())
    assert [s["iteration"] for s in steps] == [1, 2, 3, 4, 5]
    assert any("identity verified" in s["observation"] for s in steps)
def test_reasoning_steps_capped():
    assert len(reasoning_steps(case(), max_iterations=2)) == 2
def test_sample_outcomes():
    statuses = [run_delegation(c)["status"] for c in sample_cases()]
    assert statuses == ["refunded", "pending_human_approval", "blocked_unverified", "needs_evidence"]
def test_every_outcome_has_record():
    for c in sample_cases():
        r = run_delegation(c)
        assert r["execution_record"] and r["record_id"].startswith("EXEC-")
def test_reject_nonpositive_amount():
    with pytest.raises(ValueError): case(amount=0)
    with pytest.raises(ValueError): case(amount=-5)
def test_absent_amount_rejected():
    with pytest.raises(ValueError): case(amount=None)
def test_reject_unknown_reason():
    with pytest.raises(ValueError): case(reason="changed_my_mind")
def test_reject_missing_ids():
    with pytest.raises(ValueError): case(order_id="")
def test_threshold_constant_positive():
    assert HUMAN_APPROVAL_THRESHOLD > 0
