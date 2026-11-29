"""Fetch the counts of an already-submitted IQM job and merge them into a result file.

Usage: python fetch_job.py --qc emerald --job <job id> --out results/iqm_hardware_n20.json
       --layout <comma-separated qubits> --dt 0.3 --tmax 2.4
(Used when the job ran fine but the submitting script stopped before saving.)
"""
import argparse
import datetime as dt
import json
import os

import numpy as np
from iqm.qiskit_iqm import IQMProvider

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="https://resonance.iqm.tech")
ap.add_argument("--qc", required=True)
ap.add_argument("--job", required=True)
ap.add_argument("--layout", required=True)
ap.add_argument("--dt", type=float, required=True)
ap.add_argument("--tmax", type=float, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--calib-job", help="also fetch a readout-calibration job (all-0 / all-1) and store it as calib_counts")
args = ap.parse_args()

provider = IQMProvider(args.url, quantum_computer=args.qc)
job = provider.get_backend().retrieve_job(args.job)
print("status:", job.status())
res = job.result()
times = np.round(np.arange(0, args.tmax + 1e-9, args.dt), 3)
counts = [res.get_counts(i) for i in range(len(times))]
layout = [int(q) for q in args.layout.split(",")]
out = json.load(open(args.out)) if os.path.exists(args.out) else {}
out.update(backend=args.qc, quantum_computer=args.qc, layout=layout, n=len(layout),
           job_ids={**out.get("job_ids", {}), "main": args.job},
           date=out.get("date", dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")),
           shots=sum(counts[0].values()), times=times.tolist(), dt=args.dt, counts=counts)
if args.calib_job:
    rc = provider.get_backend().retrieve_job(args.calib_job).result()
    out.update(calib_counts=[rc.get_counts(i) for i in range(2)], calib_shots=sum(rc.get_counts(0).values()),
               job_ids={**out["job_ids"], "calib": args.calib_job})
json.dump(out, open(args.out, "w"), indent=1)
print("saved", args.out)
