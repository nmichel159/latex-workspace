"""Hub-free designs (min-formula/gen.py, class Abs) with ties on both sides, and moves for the searches of f-hunt.

A design: word of 'E' (high) and 'F' (low) core elements, classes cls (ties), strict pairs (low class, high class),
contacts mA (e, f) = e and f meet above, mB (f, e) = they meet below.  Abs.build gives the instance and the planted walk.
Invariant kept by every move: every non-strict cross pair (f, e) has a contact (P2 of the abstract model).
"""
import random

import fh_core  # noqa: F401  (paths)
from gen import Abs, mutate, _fix_ties  # noqa: E402


def new_class(d):
    used = set(d.cls)
    for x, y in d.strict:
        used.add(x)
        used.add(y)
    return max(used) + 1 if used else 0


def fix_contacts(d, rng, pA=0.5):
    for e in d.E():
        for f in d.F():
            if not d.is_strict(f, e) and (e, f) not in d.mA and (f, e) not in d.mB:
                if rng.random() < pA:
                    d.mA.add((e, f))
                else:
                    d.mB.add((f, e))


def rand_design(rng, r=None, nties=4, pstrict=None, pA=None, block=None, pAB=None):
    r = r or rng.randint(10, 22)
    pstrict = rng.uniform(0, 0.4) if pstrict is None else pstrict
    pA = rng.uniform(0.3, 0.7) if pA is None else pA
    pAB = rng.uniform(0, 0.3) if pAB is None else pAB
    if block is None:
        block = rng.random() < 0.4
    if block:
        n = rng.randint(4, r - 4)
        word = "E" * n + "F" * (r - n)
    else:
        word = "".join(rng.choice("EF") for _ in range(r))
    d = Abs(word)
    for e in d.E():
        for f in d.F():
            x = rng.random()
            if x < pstrict:
                d.strict.add((d.cls[f], d.cls[e]))
            elif x < pstrict + pAB:
                d.mA.add((e, f))
                d.mB.add((f, e))
            elif rng.random() < pA:
                d.mA.add((e, f))
            else:
                d.mB.add((f, e))
    Es, Fs = d.E(), d.F()
    for grp in (Es, Fs):
        for _ in range(rng.randint(1, nties)):
            if len(grp) >= 2:
                p, q = rng.sample(grp, 2)
                d.tie(p, q)
    _fix_ties(d)
    return d


def untie(d, rng):
    """Move one element of a class with two or more elements into a new class; strict pairs are copied."""
    cnt = {}
    for c in d.cls:
        cnt[c] = cnt.get(c, 0) + 1
    cand = [p for p in range(len(d.word)) if cnt[d.cls[p]] >= 2]
    if not cand:
        return "none"
    p = rng.choice(cand)
    old = d.cls[p]
    c = new_class(d)
    d.cls[p] = c
    add = set()
    for x, y in d.strict:
        if x == old:
            add.add((c, y))
        if y == old:
            add.add((x, c))
    d.strict |= add
    return "untie"


def retie(d, rng):
    """Move one element into the class of another element of the same type."""
    p = rng.randrange(len(d.word))
    same = [q for q in range(len(d.word)) if q != p and d.word[q] == d.word[p] and d.cls[q] != d.cls[p]]
    if not same:
        return "none"
    q = rng.choice(same)
    d.cls[p] = d.cls[q]
    _fix_ties(d)
    return "retie"


def reindex(d, keep, newword=None):
    """Keep the positions in `keep` (sorted old positions); return the new design."""
    mp = {p: i for i, p in enumerate(keep)}
    e = Abs("".join(d.word[p] for p in keep) if newword is None else newword)
    e.cls = [d.cls[p] for p in keep]
    e.strict = set(d.strict)
    e.mA = {(mp[a], mp[b]) for a, b in d.mA if a in mp and b in mp}
    e.mB = {(mp[a], mp[b]) for a, b in d.mB if a in mp and b in mp}
    e.left, e.right = d.left, d.right
    return e


def delete(d, rng, rmin=8):
    if len(d.word) <= rmin:
        return None
    p = rng.randrange(len(d.word))
    keep = [q for q in range(len(d.word)) if q != p]
    e = reindex(d, keep)
    if not e.E() or not e.F():
        return None
    return e


def insert(d, rng, rmax=40, pA=0.5):
    """Insert a new core element (new class, or tied with an element of the same type) at a random place."""
    if len(d.word) >= rmax:
        return None
    r = len(d.word)
    at = rng.randint(0, r)
    typ = rng.choice("EF")
    word = d.word[:at] + [typ] + d.word[at:]
    keep = list(range(r))
    mp = {p: (p if p < at else p + 1) for p in keep}
    e = Abs("".join(word))
    e.cls = d.cls[:at] + [None] + d.cls[at:]
    same = [p for p in range(r) if d.word[p] == typ]
    if same and rng.random() < 0.5:
        e.cls[at] = d.cls[rng.choice(same)]
    else:
        e.cls[at] = new_class(d)
    e.strict = set(d.strict)
    e.mA = {(mp[a], mp[b]) for a, b in d.mA}
    e.mB = {(mp[a], mp[b]) for a, b in d.mB}
    e.left, e.right = d.left, d.right
    # contacts of the new element (if its class is new): copy a random element of the same type, or random cells
    if same and rng.random() < 0.5:
        src = mp[rng.choice(same)]
        if typ == "E":
            for f in e.F():
                if (src, f) in e.mA:
                    e.mA.add((at, f))
                if (f, src) in e.mB:
                    e.mB.add((f, at))
        else:
            for g in e.E():
                if (g, src) in e.mA:
                    e.mA.add((g, at))
                if (src, g) in e.mB:
                    e.mB.add((at, g))
    fix_contacts(e, rng, pA)
    return e


def move(d, rng):
    """One random move; returns (kind, new design) or (kind, None)."""
    x = rng.random()
    if x < 0.55:
        e = d.copy()
        k = mutate(e, rng)
        return k, (None if k == "none" else e)
    if x < 0.65:
        e = d.copy()
        k = untie(e, rng)
        return k, (None if k == "none" else e)
    if x < 0.78:
        e = d.copy()
        k = retie(e, rng)
        return k, (None if k == "none" else e)
    if x < 0.89:
        return "insert", insert(d, rng)
    return "delete", delete(d, rng)


def build_checked(d, budget=None):
    """(I, P) if the design gives a yes-instance with P2 and P shortest, else None."""
    from fh_core import shortest_ok, Budget, ClaimFail
    if not d.repair():
        return None
    try:
        I, P = d.build()
        if shortest_ok(I, P, budget or fh_core.BUDGET):
            return I, P
    except (Budget, ClaimFail):
        return None
    return None
