"""Extra hardware jobs: readout calibration, and a longer chain.

Usage (PowerShell, IQM_TOKEN set):
    # readout calibration on the same qubits as the 10-spin run
    python run_extra.py --qc garnet --calib-only --layout-from results/iqm_hardware.json --out results/iqm_calib_garnet.json
    # 20-spin light cone (+ its own readout calibration) on a larger QPU
    python run_extra.py --qc emerald --n 20 --dt 0.3 --tmax 2.4 --out results/iqm_hardware_n20.json

Readout calibration = two circuits: prepare all-0 and all-1, then measure.
From them we get each qubit's P(read 1 | 0) and P(read 0 | 1), which the
notebook uses for tensored readout-error mitigation.
"""
import argparse
import datetime as dt
import json
import os

import numpy as np
from qiskit import QuantumCircuit, transpile
from iqm.qiskit_iqm import IQMProvider

from lightcone import find_line, lean_trotter_circuit

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="https://resonance.iqm.tech")
ap.add_argument("--qc", required=True)
ap.add_argument("--n", type=int, default=10)
ap.add_argument("--dt", type=float, default=0.25)
ap.add_argument("--tmax", type=float, default=2.0)
ap.add_argument("--shots", type=int, default=1000)
ap.add_argument("--calib-shots", type=int, default=4000)
ap.add_argument("--calib-only", action="store_true")
ap.add_argument("--layout-from", help="reuse the qubit line stored in an earlier result file")
ap.add_argument("--layout", help="comma-separated physical qubits for the chain (e.g. from pick_line.py)")
ap.add_argument("--brick", action="store_true", help="even/odd (brickwork) ordering of the ZZ gates")
ap.add_argument("--reverse", action="store_true", help="staircase from the right end (mirror image)")
ap.add_argument("--flip", action="store_true", help="write each ZZ gate as rzz(i+1, i): same operator, other qubit gets the single-qubit rotations")
ap.add_argument("--out", required=True)
ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

if "IQM_TOKEN" not in os.environ:
    raise SystemExit("Set the IQM_TOKEN environment variable first.")

backend = IQMProvider(args.url, quantum_computer=args.qc).get_backend()
print("backend:", backend.name, "| qubits:", backend.num_qubits)

if args.layout:
    line = [int(q) for q in args.layout.split(",")]
elif args.layout_from:
    line = json.load(open(args.layout_from))["layout"]
else:
    line = find_line(backend.coupling_map.get_edges(), args.n)
n = len(line)
print("chain on physical qubits:", line)


def calib_circuits(n):
    c0 = QuantumCircuit(n)
    c0.measure_all()
    c1 = QuantumCircuit(n)
    c1.x(range(n))
    c1.measure_all()
    return [c0, c1]


cal = transpile(calib_circuits(n), backend, initial_layout=line, optimization_level=1, seed_transpiler=1)

times = np.array([])
tq = []
if not args.calib_only:
    times = np.round(np.arange(0, args.tmax + 1e-9, args.dt), 3)
    circs = [lean_trotter_circuit(n, t, int(round(t / args.dt)), 1.0, 1.0, brick=args.brick, reverse=args.reverse, flip=args.flip) for t in times]
    tq = transpile(circs, backend, initial_layout=line, optimization_level=3, seed_transpiler=1)
    for t, c in zip(times, tq):
        ops = c.count_ops()
        print(f"t={t:4.2f}  depth={c.depth():4d}  cz={ops.get('cz', 0):4d}  swaps={ops.get('swap', 0)}")
if args.dry_run:
    raise SystemExit("dry run: nothing submitted")

jobs = {}
if tq:
    jobs["main"] = backend.run(tq, shots=args.shots)
    print("submitted main job:", jobs["main"].job_id())
jobs["calib"] = backend.run(cal, shots=args.calib_shots)
print("submitted calibration job:", jobs["calib"].job_id())

out = json.load(open(args.out)) if (args.calib_only and os.path.exists(args.out)) else {}
out.update({
    "backend": backend.name,
    "quantum_computer": args.qc,
    "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "layout": line,
    "n": n,
    "job_ids": {**out.get("job_ids", {}), **{k: str(j.job_id()) for k, j in jobs.items()}},
})
if tq:
    r = jobs["main"].result()
    out.update(shots=args.shots, times=times.tolist(), dt=args.dt, brick=args.brick, reverse=args.reverse,
               counts=[r.get_counts(i) for i in range(len(tq))])
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w"), indent=1)
rc = jobs["calib"].result()
out.update(calib_shots=args.calib_shots, calib_counts=[rc.get_counts(i) for i in range(2)])
os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
json.dump(out, open(args.out, "w"), indent=1)
print("saved", args.out)
