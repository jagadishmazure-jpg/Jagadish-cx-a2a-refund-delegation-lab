import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))
from cx_a2a_refund.core import run_delegation, sample_cases

print("NorthHarvest Care (fictional) A2A refund delegation")
for c in sample_cases():
    r = run_delegation(c)
    print(f"- {r['case_id']} order {r['order_id']} amount={r['amount']:.2f} status={r['status']} record={r['record_id']}")
    for s in r["execution_record"]:
        print(f"    {s['agent']}: {s['decision']} - {s['note']}")
    print(f"    reasoning iterations: {len(r['reasoning_steps'])}")
