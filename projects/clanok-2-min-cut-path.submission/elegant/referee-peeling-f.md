# Referee report on solver peeling-f (referee-peeling-f)

Working file of an AI referee. Programs: `referee-peeling-f/`. Started 2026-11-11.

## 0. State
- No earlier report existed; started fresh 2026-11-11.
- Reviewed files (SHA-256):
  - `peeling-f.md` A099D3D90A0AB855E432BC4880835B112E2B633C0558FFCF1CEB6E9FBC067BC5
  - `peeling-f/frag-c16-proof.tex` DADF417E852D74D48EA844B16E9A6572F9B42AC432F45F2CCD0682488018D3B6
  - `peeling-f/pf_core.py` 8B0BAD9199097FBBB109D263CC6F1A2C4436DABBCA2343B255BFEEF07E7344B5
  - `peeling-f/pf_run.py` B0BEBCB65D8E0C58238A694A6BAF4E8C3461FADF63D4D6326E102A8459C029B2
  - `peeling-f/splice.py` D9FF02E8E478702F1A9ECE3FD1869E02C2DF309A715A7AE5E46399B119B71653
  - `main.tex` (current, 1551 lines) 62DAE9448F64DCFC0E57AED0BA62209115F4EE9744160D027EB1068F86A0E23D
- 19:40 Background: PIDs 14356, 11392 (`rrun.py planted 501/502 480 40`, end by themselves after 8 min).
- Done: read main.tex 1151-1510, the whole fragment and splice.py; hand check of every step (Section 1); own checker
  `rc16.py` (the fragment step by step, asserts, own atoms) and runner `rrun.py`; saved files run (Section 2).
- Next: tiny exhaustive run, planted results, spliced build in `tmp/referee-peeling-f/`.

## 1. Hand check (preliminary findings)
- pf-C16: every step of the fragment re-derived; no gap found (details in the final section).
- pf-frag: `splice.py` misses two stale numbers: main.tex line 237 ("at most $24$ elements", Techniques) and line 1510
  ("The exponent $26$ comes from the $24$ elements", Conclusion). Repair: change them to 16 and 18.
- pf-U20: "the article's case analysis unchanged" leaves the crossing step with `tau* - sigma* >= 4` only (margins 2
  give `Pos[a] subseteq [sigma*+2, tau*-2]`), which is not enough for `lem:pa-one` (needs > 4). Repair: treat `R_0` or
  `C_0` with at most four classes before the crossing (as C16x does); then the spans are >= 12.
