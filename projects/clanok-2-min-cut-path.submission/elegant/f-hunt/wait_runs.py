"""Wait until a far-pair run writes a record file with value >= THRESH, or fewer than 2 runs are alive, or SECONDS pass.
Usage: wait_runs.py SECONDS THRESH LOG [LOG ...]   (prints the reason and the last 'new best' line of each log)"""
import glob
import subprocess
import sys
import time

secs, thresh, logs = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
t0 = time.time()


def alive():
    out = subprocess.run(["ps", "-ef"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return sum(1 for line in out.splitlines() if "fh_sa2" in line and "python" in line)


def recs():
    r = []
    for lg in logs:
        for f in glob.glob(lg + ".rec*.inst.json"):
            v = int(f.split(".rec")[1][:2])
            if v >= thresh:
                r.append(f)
    return r


reason = "timeout"
while time.time() - t0 < secs:
    if recs():
        reason = "record %s" % recs()
        break
    if alive() < 2:
        reason = "runs alive: %d" % alive()
        break
    time.sleep(20)
print(reason, "after %.0f s" % (time.time() - t0))
for lg in logs:
    best = [l for l in open(lg, encoding="utf-8") if "new best" in l]
    its = [l for l in open(lg, encoding="utf-8") if " it " in l]
    print("==", lg)
    if best:
        print(best[-1][:900])
    if its:
        print(its[-1][:500])
