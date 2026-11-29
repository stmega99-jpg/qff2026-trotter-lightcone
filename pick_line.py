"""Pick the chain of qubits with the lowest expected error from the live IQM calibration data.

Usage: python pick_line.py --qc garnet --n 10 --cz-per-edge 14 [--compare results/iqm_hardware.json]
Writes private/line_choice_<qc>.json (git-ignored) (errors per edge/qubit for the old and the new line).
"""
import argparse
import datetime as dt
import json
import os

from iqm.qiskit_iqm import IQMProvider

from lightcone import best_line, errors_from_target, line_cost

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="https://resonance.iqm.tech")
ap.add_argument("--qc", required=True)
ap.add_argument("--n", type=int, default=10)
ap.add_argument("--cz-per-edge", type=int, default=14, help="2 CZ per RZZ x number of ZZ layers in the deepest circuit")
ap.add_argument("--compare", help="earlier result file whose layout to score")
args = ap.parse_args()

backend = IQMProvider(args.url, quantum_computer=args.qc).get_backend(use_metrics=True)
cz, ro = errors_from_target(backend)
if not any(cz.values()):
    raise SystemExit("No CZ error data in the backend target (quality metrics not available).")
line, cost = best_line(cz, ro, args.n, args.cz_per_edge)


def describe(l):
    return {"layout": l, "cost": line_cost(l, cz, ro, args.cz_per_edge),
            "cz_errors": [cz[tuple(sorted(e))] for e in zip(l, l[1:])],
            "readout_errors": [ro[q] for q in l]}


out = {"backend": backend.name, "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
       "cz_per_edge": args.cz_per_edge, "best": describe(line),
       "all_cz_errors": {f"{a}-{b}": e for (a, b), e in sorted(cz.items())}}
if args.compare:
    out["old"] = describe(json.load(open(args.compare))["layout"])
for k in ("old", "best"):
    if k in out:
        d = out[k]
        print(f"{k:5s} line {d['layout']}  expected errors {d['cost']:.3f}")
        print("      CZ errors:", [round(e, 4) for e in d["cz_errors"]])
        print("      readout:  ", [round(e, 4) for e in d["readout_errors"]])
vals = sorted(cz.values())
print(f"CZ error on this chip: best {vals[0]:.4f}, median {vals[len(vals)//2]:.4f}, worst {vals[-1]:.4f}")

os.makedirs("private", exist_ok=True)
json.dump(out, open(f"private/line_choice_{args.qc}.json", "w"), indent=1)
print(f"saved private/line_choice_{args.qc}.json (not committed: IQM calibration data)")
