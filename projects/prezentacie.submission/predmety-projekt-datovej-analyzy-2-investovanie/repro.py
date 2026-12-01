"""The reproduction package of the last slide: REPRODUKCIA.md, every program and the code of every slide as one plain text.
python repro.py <workspace root>  -> <talk>/reprodukcia.html (included in the deck); run before a build when any program or drawer changed.
python repro.py <workspace root> check <text file>: unpacks the text in memory and compares it with the files on disk"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(sys.argv[1])
S, T = "projects/prezentacie.submission/predmety-projekt-datovej-analyzy-2-investovanie/", "projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie/"
FILES = [S + "nn2000/" + f for f in ("fetch.py", "fetch_rest.py", "shiller_csv.ps1", "fetch_firms.py", "nets.py", "pe.py", "articles.py", "growth.py", "growth_results.py", "growth.json",
                                     "ep.py", "inv.py", "siete.py", "siete_check.py")]
FILES += [S + "rent/data.py"]
FILES += [S + "sviecky_vahy/cnn_sviecky_vahy.py"]
FILES += [S + "sp500/" + f for f in ("fetch.py", "nn.py", "nn.json", "weights.js")] + [S + f for f in ("verify.py", "verify-js.json", "manifest.py", *(f"agents_{x}" for x in ("fit.py", "curve.py", "mood.py", "long.py", "calib.py", "calib.json", "data.py", "2015.json", "2026.json", "long.json")), "code_tabs.py", "new_code.py", "moved_code.py")]
FILES += [T + f for f in ("prebuild.py", "precompute.js", "manifest.js", "cards.js", "algos.js", "widgets.js")]
A, B = "=====SUBOR: {}=====\n", "=====KONIEC=====\n"


def read(f):
    t = open(os.path.join(ROOT, f), encoding="utf-8-sig").read()
    return t if t.endswith("\n") else t + "\n"


def slide_codes():
    sys.path.insert(0, HERE)
    import code_tabs as C
    t = read(T + "main.qmd")
    slides, D, full, nc = C.build(t)
    prov, order, out = {}, {}, []
    H = C.heads(t)
    for title, a, b in slides:
        order[title] = 1 + sum(h[1] <= a for h in H)
    for title, (_, _, _, code) in D.items():
        if not title.startswith(C.KEEP):
            for n, _ in C.split(code):
                for x in C.defined(n):
                    prov.setdefault(x, [])
                    if title not in prov[x]:
                        prov[x].append(title)
    C.IMPORTS.clear()
    for title, code in nc.HIDDEN.items():
        out.append((f"kody_slajdov/{re.sub('[^0-9A-Za-zÀ-ž]+', '_', title)}.py", code.rstrip() + "\n"))
    for title, k in order.items():
        if title not in D or title.startswith("Matematika"):
            continue
        code = D[title][3]
        dep = []
        if not title.startswith(C.KEEP):
            C.IMPORTS[title] = []
            dep = list(dict.fromkeys(p for p, _, _ in C.needed(title, code, prov, D) if p != title))
        need = "".join(f"# potrebuje: {f'slajd {order[p]}, ' if p in order else ''}{p}\n" for p in dep)
        n = sum(f.startswith(f"kody_slajdov/slajd_{k:03d}") for f, _ in out)
        out.append((f"kody_slajdov/slajd_{k:03d}{'' if not n else chr(97 + n)}.py", f"# slajd {k}: {title}\n{need}\n{code.rstrip()}\n"))
    return out


def package():
    parts = [(f, read(f)) for f in FILES] + slide_codes()
    head = read(S + "REPRODUKCIA.md")
    return head + "".join(f"{f}\n" for f, _ in parts) + "\n" + "".join(A.format(f) + x + B for f, x in parts), parts


if __name__ == "__main__":
    text, parts = package()
    if sys.argv[2:3] == ["check"]:
        got = dict(re.findall(r"^=====SUBOR: (.+?)=====\n(.*?)^=====KONIEC=====$", open(sys.argv[3], encoding="utf-8", newline="").read(), re.S | re.M))
        bad = [f for f, x in parts if got.get(f) != x]
        for f, x in got.items():
            if f.endswith(".py"):
                compile(x, f, "exec")
        print(len(got), "files unpacked,", len(bad), "different from the disk", bad[:5])
        sys.exit(bool(bad) or len(got) != len(parts))
    assert text.count("=====SUBOR: ") >= len(parts)
    open(os.path.join(ROOT, T, "reprodukcia.html"), "w", encoding="utf-8", newline="").write('<pre id="reprodukcia" hidden>\n' + text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + "</pre>\n")
    print(len(parts), "files,", len(text), "characters")
