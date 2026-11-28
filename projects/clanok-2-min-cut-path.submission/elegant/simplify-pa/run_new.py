"""Runs checks/run_planted.py with construct replaced by new_proof.construct_new (the shortened proof).

Usage: run_new.py SEED BASE SECONDS MOVES LOG
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import new_proof  # noqa: E402  (puts checks/ on sys.path)
import run_planted  # noqa: E402

run_planted.HERE = HERE  # counterexamples go to simplify-pa/runs/ce, never into checks/
run_planted.construct = new_proof.construct_new
run_planted.general_claim = lambda *a, **k: None

if __name__ == "__main__":
    run_planted.main()
