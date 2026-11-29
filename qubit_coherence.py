"""Print T1 / T2 of the chain qubits from IQM's live calibration data.

Usage: python qubit_coherence.py --qc garnet --layout 0,1,4,3,2,7,8,9,10,5
Writes private/coherence_<qc>.json (git-ignored).
"""
import argparse
import datetime as dt
import json
import os

from iqm.qiskit_iqm import IQMProvider

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="https://resonance.iqm.tech")
ap.add_argument("--qc", required=True)
ap.add_argument("--layout", required=True)
args = ap.parse_args()

backend = IQMProvider(args.url, quantum_computer=args.qc).get_backend(use_metrics=True)
os.makedirs("private", exist_ok=True)
line = [int(q) for q in args.layout.split(",")]
props = backend.target.qubit_properties
rows = []
for site, q in enumerate(line):
    p = props[q] if props else None
    t1 = getattr(p, "t1", None)
    t2 = getattr(p, "t2", None)
    rows.append({"site": site, "qubit": q, "t1_us": None if t1 is None else t1 * 1e6, "t2_us": None if t2 is None else t2 * 1e6})
    print(f"site {site}  qubit {q:2d}  T1 = {rows[-1]['t1_us']} us  T2 = {rows[-1]['t2_us']} us")
json.dump({"backend": backend.name, "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "layout": line, "qubits": rows}, open(f"private/coherence_{args.qc}.json", "w"), indent=1)
print(f"saved private/coherence_{args.qc}.json (not committed: IQM calibration data)")
