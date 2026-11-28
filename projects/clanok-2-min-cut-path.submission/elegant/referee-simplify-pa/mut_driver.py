"""Sensitivity runs: each mutation of refcheck (REF_MUT names) in turn, in one process, through ref_run.main.

Usage: mut_driver.py SECONDS MOVES SEED MUT:BASE [MUT:BASE ...]
Each run writes logs/mut-<MUT>-<BASE>.txt.  The process id is written first to logs/mut-driver-<SEED>.pid.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refcheck  # noqa: E402
import ref_run  # noqa: E402


def main():
    secs, moves, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    with open(os.path.join(HERE, "logs", "mut-driver-%d.pid" % seed), "w", encoding="utf-8") as f:
        print(os.getpid(), file=f)
    for k, spec in enumerate(sys.argv[4:]):
        mut, base = spec.split(":")
        refcheck.MUT.clear()
        refcheck.MUT.add(mut)
        log = os.path.join(HERE, "logs", "mut-%s-%s.txt" % (mut, base))
        sys.argv = ["ref_run.py", str(seed + k), base, secs, moves, log]
        ref_run.main()


if __name__ == "__main__":
    main()
