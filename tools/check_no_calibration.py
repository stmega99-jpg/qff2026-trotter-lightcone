"""Refuse to commit IQM device calibration data.

Run by the git pre-commit hook (install with: python tools/check_no_calibration.py --install).
It checks the staged files for paths and JSON keys that only appear in calibration data
written by pick_line.py / qubit_coherence.py. Our own measurement counts (counts, calib_counts)
are allowed: they are the results of our own jobs.
"""
import pathlib
import subprocess
import sys

BLOCKED_PATHS = ("private/", "line_choice", "coherence_", "calibration_metrics", "quality_metric")
BLOCKED_KEYS = ('"all_cz_errors"', '"cz_errors"', '"readout_errors"', '"t1_us"', '"t2_us"')

HOOK = """#!/bin/sh
python tools/check_no_calibration.py || exit 1
"""


def main():
    if "--install" in sys.argv:
        hook = pathlib.Path(".git/hooks/pre-commit")
        hook.write_text(HOOK, encoding="utf-8", newline="\n")
        hook.chmod(0o755)
        print("installed", hook)
        return 0
    staged = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
                            capture_output=True, text=True, check=True).stdout.split()
    bad = []
    for f in staged:
        if any(b in f.replace("\\", "/") for b in BLOCKED_PATHS):
            bad.append(f"{f}: path looks like calibration data")
            continue
        blob = subprocess.run(["git", "show", f":{f}"], capture_output=True).stdout
        text = blob.decode("utf-8", errors="ignore")
        hits = [k for k in BLOCKED_KEYS if k in text and f != "tools/check_no_calibration.py"]
        if hits:
            bad.append(f"{f}: contains {', '.join(hits)}")
    if bad:
        print("Commit blocked: IQM calibration data must not be committed.\n  " + "\n  ".join(bad))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
