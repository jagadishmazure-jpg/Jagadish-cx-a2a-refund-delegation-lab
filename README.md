# CX A2A Refund Delegation Lab

By Aventure Cloud

## Recruiter summary

Agent-to-agent (A2A) refund delegation for fictional NorthHarvest Care: triage, identity verification, damage review, and approve/refund as separate agents, with visible iterative reasoning steps, a human-approval threshold, and an execution record for every outcome. Offline, deterministic, standard library only, fictional NorthHarvest Care data. 20 tests.

## Architecture

```mermaid
flowchart LR
  Triage[Triage agent] --> Verify[Verify agent]
  Verify --> Damage[Damage review agent]
  Damage --> Approve{Approve agent: threshold check}
  Approve -->|within limit| Refund[Refund executed + record]
  Approve -->|over limit| Human[Human approval queue]
```

## How it works

Core logic lives in `src/cx_a2a_refund/core.py` as small dataclasses and pure functions. `demo.py` prints a worked example; `eval_gate.py` checks real behaviour including bypass, reject, and absent-input cases and exits non-zero on failure. Knowledge notes are in `knowledge/`.

## Real run output

`python3 demo.py`:

```text
NorthHarvest Care (fictional) A2A refund delegation
- C-101 order NH-9001 amount=45.00 status=refunded record=EXEC-C-101-refunded
    triage: routed - damaged_item refund routed to verification
    verify: passed - identity verified against order
    damage_review: passed - evidence sufficient for the claim type
    approve: approved - within threshold, no repeat pattern
    refund: executed - refund of 45.00 issued to original payment method
    reasoning iterations: 5
- C-102 order NH-9002 amount=620.00 status=pending_human_approval record=EXEC-C-102-pending_human_approval
    triage: routed - service_not_delivered refund routed to verification
    verify: passed - identity verified against order
    damage_review: passed - evidence sufficient for the claim type
    approve: human_approval_required - amount 620.00 exceeds threshold 250.00
    reasoning iterations: 5
- C-103 order NH-9003 amount=30.00 status=blocked_unverified record=EXEC-C-103-blocked_unverified
    triage: routed - wrong_item refund routed to verification
    verify: blocked - identity not verified; refund cannot proceed
    reasoning iterations: 5
- C-104 order NH-9004 amount=75.00 status=needs_evidence record=EXEC-C-104-needs_evidence
    triage: routed - damaged_item refund routed to verification
    verify: passed - identity verified against order
    damage_review: evidence_requested - damaged_item claim needs photo_of_damage evidence
    reasoning iterations: 5
```

`python3 eval_gate.py`:

```text
PASS: sample delegation outcomes
PASS: force_approve cannot bypass identity (bypass rejected)
PASS: force_approve cannot bypass human threshold (bypass rejected)
PASS: absent damage evidence requests evidence
PASS: zero amount rejected
PASS: unknown reason rejected
GATE: PASS
```

## How to run

```bash
python3 demo.py
python3 eval_gate.py
python3 -m pytest -q   # with PYTHONPATH=src, or uv run --with pytest python -m pytest -q
```

## Honest limits

Agents here are deterministic functions, not live agent-to-agent protocol calls. No payment is moved; the execution record is an in-memory teaching artifact. Nothing is deployed.
