"""Run the light-cone circuits on an IQM quantum computer via IQM Resonance.

Usage (PowerShell):
    $env:IQM_TOKEN = "<your token from the Resonance dashboard>"
    python run_on_iqm.py --qc <quantum computer name> [--shots 1000]

Everything goes out as ONE job (9 circuits: t = 0, 0.25, ..., 2.0 with dt = 0.25),
and the raw counts are written to results/iqm_hardware.json. The notebook
picks that file up automatically.
"""
import argparse
import datetime as dt
import json
import os

import numpy as np
from qiskit import transpile
from iqm.qiskit_iqm import IQMProvider

from lightcone import find_line, lean_trotter_circuit

N, J, H_FIELD, DT, T_MAX = 10, 1.0, 1.0, 0.25, 2.0

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="https://resonance.iqm.tech")
ap.add_argument("--qc", required=True, help="quantum computer name shown in the Resonance dashboard")
ap.add_argument("--shots", type=int, default=1000)
ap.add_argument("--dry-run", action="store_true", help="transpile and print, do not submit")
args = ap.parse_args()

if "IQM_TOKEN" not in os.environ:
    raise SystemExit("Set the IQM_TOKEN environment variable first.")

provider = IQMProvider(args.url, quantum_computer=args.qc)
backend = provider.get_backend()
print("backend:", backend.name, "| qubits:", backend.num_qubits)

line = find_line(backend.coupling_map.get_edges(), N)
print("chain mapped to physical qubits:", line)

times = np.round(np.arange(0, T_MAX + 1e-9, DT), 3)
circs = [lean_trotter_circuit(N, t, int(round(t / DT)), J, H_FIELD) for t in times]
tq = transpile(circs, backend, initial_layout=line, optimization_level=3, seed_transpiler=1)
for t, c in zip(times, tq):
    print(f"t={t:4.2f}  depth={c.depth():4d}  cz={c.count_ops().get('cz', 0):4d}  swaps={c.count_ops().get('swap', 0)}")
if args.dry_run:
    raise SystemExit("dry run: nothing submitted")

job = backend.run(tq, shots=args.shots)
print("submitted job:", job.job_id())
res = job.result()
out = {
    "backend": backend.name,
    "quantum_computer": args.qc,
    "job_id": str(job.job_id()),
    "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "layout": line,
    "shots": args.shots,
    "times": times.tolist(),
    "dt": DT,
    "counts": [res.get_counts(i) for i in range(len(tq))],
}
os.makedirs("results", exist_ok=True)
json.dump(out, open("results/iqm_hardware.json", "w"), indent=1)
print("saved results/iqm_hardware.json")
