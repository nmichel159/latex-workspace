"""Print the matrix of a design: rows = core lows (F), columns = core highs (E); s = strict f < e, A = meet above (f in C(e)),
B = meet below (e in C'(f)), . = none of these recorded, T = tied.  Usage: show.py DESIGN.json..."""
import json
import sys

from gen import Abs

for path in sys.argv[1:]:
    d = Abs.from_json(json.load(open(path, encoding="utf-8")))
    F, E = d.F(), d.E()
    print(path, "word", "".join(d.word))
    print("      " + " ".join("%3s" % ("E%d" % e) for e in E))
    for f in F:
        row = []
        for e in E:
            c = ""
            if d.is_strict(f, e):
                c += "s"
            if (e, f) in d.mA:
                c += "A"
            if (f, e) in d.mB:
                c += "B"
            row.append("%3s" % (c or "."))
        print("%5s " % ("F%d" % f) + " ".join(row))
