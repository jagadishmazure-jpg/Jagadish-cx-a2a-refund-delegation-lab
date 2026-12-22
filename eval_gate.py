import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))
from cx_a2a_refund.core import *

failures = []
def check(name, cond):
    print(f"{'PASS' if cond else 'FAIL'}: {name}")
    if not cond: failures.append(name)

statuses = [run_delegation(c)["status"] for c in sample_cases()]
check("sample delegation outcomes", statuses == ["refunded", "pending_human_approval", "blocked_unverified", "needs_evidence"])
check("force_approve cannot bypass identity (bypass rejected)",
      run_delegation(RefundCase("C-9", "NH-9", 20, "wrong_item", False), force_approve=True)["status"] == "blocked_unverified")
check("force_approve cannot bypass human threshold (bypass rejected)",
      run_delegation(RefundCase("C-10", "NH-10", 900, "wrong_item", True), force_approve=True)["status"] == "pending_human_approval")
check("absent damage evidence requests evidence",
      run_delegation(RefundCase("C-11", "NH-11", 40, "damaged_item", True))["status"] == "needs_evidence")
for label, make in [("zero amount rejected", lambda: RefundCase("C", "O", 0, "wrong_item", True)),
                    ("unknown reason rejected", lambda: RefundCase("C", "O", 10, "nope", True))]:
    try:
        make(); check(label, False)
    except ValueError:
        check(label, True)
print("GATE: " + ("PASS" if not failures else f"FAIL {failures}"))
sys.exit(0 if not failures else 1)
