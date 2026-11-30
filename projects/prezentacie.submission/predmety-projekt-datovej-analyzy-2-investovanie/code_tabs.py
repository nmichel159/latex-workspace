"""Code drawers of the deck: splits the code of every slide into tabs and adds a generated tab with everything the code uses from the
drawers of other slides (class .gen), so that the code of one drawer runs on its own. The panes without .gen are the source: edit them
and run this again. New drawers come from new_code.py (title of the slide -> (button, sentence, code)).
python code_tabs.py <main.qmd> analyse | write | dump <folder>"""
import ast
import builtins
import os
import re
import symtable
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = ("Siete na váhy", "Matematika")                                                       # tabs written by hand
# where a name comes from when more drawers define it: (title of the slide that uses it or None, name) -> title of the provider
PREFER = {}


def heads(t):
    """[title, start, end] of every slide; headings inside code fences do not count"""
    out, pos, fence = [], 0, False
    for line in t.splitlines(keepends=True):
        if line.startswith("```"):
            fence = not fence
        if not fence and re.match(r"#{1,2} \S", line):
            if out:
                out[-1][2] = pos
            out.append([re.sub(r"\s*\{.*", "", line[line.index(" ") + 1:]).strip(), pos, len(t)])
        pos += len(line)
    if out:
        out[-1][2] = pos
    return out


def slides(t):
    """slides and, as units of their own, the tabs of class .auto (title = data-card); a slide ends where its first such tab begins"""
    out = []
    for title, a, b in heads(t):
        M = list(re.finditer(r'^:::::: \{\.mtab \.sl \.auto [^\n]*data-card="([^"]*)"\}\n.*?^::::::\n', t[a:b], re.S | re.M))
        out.append([title, a, a + M[0].start() if M else b])
        out += [[m[1], a + m.start(), a + m.end()] for m in M]
    return out


def drawer(s):
    m = re.search(r'<details class="code-drawer"><summary>(.*?)</summary>\n(.*?)</details>', s, re.S)
    if not m:
        return None
    body = re.sub(r"::: \{\.code-tab \.gen .*?\n```\n:::\n\n?", "", m[2], flags=re.S)
    what = re.search(r"::: \{\.drawer-what\}\n(.*?)\n:::", body, re.S)
    code = "\n\n\n".join(x.strip("\n") for x in re.findall(r"^```\{\.python\}\n(.*?)^```", body, re.S | re.M))
    return m, m[1], what[1].strip() if what else "", code


def scopes(node):
    """(names assigned at the top level, names read from the top level) of one statement"""
    top = symtable.symtable(ast.unparse(node), "x", "exec")
    put, get = set(), set()
    for q in top.get_symbols():
        if q.is_assigned() or q.is_imported() or q.is_namespace():
            put.add(q.get_name())
        if q.is_referenced():
            get.add(q.get_name())

    def walk(t):
        for c in t.get_children():
            for q in c.get_symbols():
                if q.is_global() and q.is_referenced():
                    get.add(q.get_name())
            walk(c)
    walk(top)
    for n in ast.walk(node):
        if isinstance(n, ast.Global):
            get -= set()
    return put, {x for x in get if not hasattr(builtins, x) and x not in ("__name__", "__file__")}


def defined(node):
    return scopes(node)[0]


def used(node):
    put, get = scopes(node)
    return get - put


def split(code):
    """top-level statements with their leading comments: (node, text)"""
    tree, lines, out, last = ast.parse(code), code.splitlines(), [], 0
    for n in tree.body:
        start = min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])]) - 1
        end = n.end_lineno
        while end < len(lines) and False:
            end += 1
        out.append((n, "\n".join(lines[last:end]).strip("\n")))
        last = end
    if last < len(lines) and "\n".join(lines[last:]).strip():
        n, x = out[-1]
        out[-1] = (n, x + "\n" + "\n".join(lines[last:]).rstrip())
    return out


def is_output(n):
    return isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "print"


def missing(code):
    have, need = set(), []
    for n, _ in split(code):
        have |= defined(n)
    for n, _ in split(code):
        for x in sorted(used(n)):
            if x not in have and x not in need:
                need.append(x)
    return need


def needed(title, code, prov, D, stack=()):
    """statements of other drawers that define the missing names, dependencies first: list of (provider, text)"""
    out, done = [], set()

    def pull(name, user):
        p = PREFER.get((user, name)) or PREFER.get((title, name)) or PREFER.get((None, name))
        c = [k for k in prov.get(name, []) if k != user]
        if p is None:
            m = re.findall(r"#[^\n]*", D[user][3])
            named = [k for k in c if any(k.split(":")[0].split("(")[0].strip()[:18] in x for x in m)]
            c = named if len(named) == 1 else c
            if len(c) != 1:
                ISSUES.append((title, user, name, c))
            if not c:
                return
            p = c[0]
        st = split(D[p][3])
        for k, (n, text) in enumerate(st):
            if name in defined(n) and not is_output(n):
                if "rng" in used(n):                                            # random numbers: every earlier draw of the provider must run too
                    for j, (q, _) in enumerate(st[:k]):
                        if "rng" in used(q) and not is_output(q):
                            for x in sorted(defined(q)):
                                if (p, j) not in done:
                                    pull_from(x, p)
                if (p, k) in done:
                    continue
                done.add((p, k))
                for x in sorted(used(n)):
                    own = any(x in defined(q) for q, _ in st)
                    if own:
                        for j, (q, _) in enumerate(st):
                            if x in defined(q) and (p, j) not in done and j != k:
                                pull_from(x, p)
                    else:
                        pull(x, p)
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    IMPORTS.setdefault(title, []).append(text_only(n))
                else:
                    out.append((p, k, text))

    def pull_from(name, p):
        PREFER_LOCAL = p
        st = split(D[p][3])
        for k, (n, text) in enumerate(st):
            if name in defined(n) and not is_output(n) and (p, k) not in done:
                done.add((p, k))
                for x in sorted(used(n)):
                    if any(x in defined(q) for q, _ in st):
                        pull_from(x, p)
                    else:
                        pull(x, p)
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    IMPORTS.setdefault(title, []).append(text_only(n))
                else:
                    out.append((p, k, text))
    for x in missing(code):
        pull(x, title)
    return out


def text_only(n):
    return ast.unparse(n)


ISSUES, IMPORTS = [], {}


def tabs_of(code):
    """own code -> [(name, text)]; joined with blank lines they are the code again"""
    st, groups = split(code), []
    for n, x in st:
        d = isinstance(n, (ast.FunctionDef, ast.ClassDef))
        size = x.count("\n") + 1
        if d and (not groups or groups[-1][0] != "def" or groups[-1][2] + size > 34):
            groups.append(["def", [], 0, []])
        elif not d and (not groups or groups[-1][0] != "run"):
            groups.append(["run", [], 0, []])
        groups[-1][1].append(x)
        groups[-1][2] += size
        groups[-1][3].append(n)
    if len(groups) > 2 and groups[0][0] == "run" and groups[0][2] <= 2:          # a lone import line joins the first functions
        groups[1][1] = groups[0][1] + groups[1][1]
        groups.pop(0)
    out = []
    for i, (k, xs, size, ns) in enumerate(groups):
        if k == "def":
            names = [n.name for n in ns if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
            name = names[0] if len(names) == 1 else f"{names[0]} a ďalšie" if len(names) > 2 else " a ".join(names)
        else:
            name = ("Nastavenie" if i == 0 and len(groups) > 1 else "Výpočet" if i == len(groups) - 1 else "Krok")
        out.append([name, "\n\n\n".join(xs) if k == "def" else "\n".join(xs)])
    while len(out) > 9:                                                         # join the two shortest neighbours
        j = min(range(len(out) - 1), key=lambda q: out[q][1].count("\n") + out[q + 1][1].count("\n"))
        out[j] = [out[j][0] if out[j][0] not in ("Krok",) else out[j + 1][0], out[j][1] + "\n\n\n" + out[j + 1][1]]
        out.pop(j + 1)
    if len(out) == 1:
        out[0][0] = "Kód"
    seen = {}
    for o in out:
        seen[o[0]] = seen.get(o[0], 0) + 1
        if seen[o[0]] > 1:
            o[0] += f" {seen[o[0]]}"
    return out


def build(t):
    import new_code
    PREFER.update(new_code.PREFER)
    S = slides(t)
    D = {}
    for title, a, b in S:
        d = drawer(t[a:b])
        if d:
            D[title] = d
    for title, (button, what, code) in new_code.NEW.items():
        if title not in D and any(title == q[0] for q in S):
            D[title] = (None, button, what, code.strip("\n"))
    for title, code in new_code.HIDDEN.items():                                 # modules that other drawers use and that are on no slide
        D[title] = (None, "", "", code)
    prov = {}
    for title, (_, _, _, code) in D.items():
        if title.startswith(KEEP):
            continue
        for n, _ in split(code):
            if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Assign, ast.Import, ast.ImportFrom, ast.For, ast.With, ast.If)):
                for x in defined(n):
                    if title not in prov.setdefault(x, []):
                        prov[x].append(title)
    full = {}
    for title, (_, _, _, code) in D.items():
        if title in new_code.HIDDEN:
            continue
        if title.startswith(KEEP):
            full[title] = ("", code)
            continue
        IMPORTS[title] = []
        dep = needed(title, code, prov, D)
        order = {k: i for i, k in enumerate(D)}
        imp = sorted(set(IMPORTS[title]))
        own_imp = {ast.unparse(n) for n, _ in split(code) if isinstance(n, (ast.Import, ast.ImportFrom))}
        imp = [x for x in imp if x not in own_imp or True]
        g = "\n".join(imp)
        last = None
        for p, k, x in dep:
            x = "\n".join(l for l in x.split("\n") if not re.match(r"#.*(používa|zo slajdu|zo snímky|v kóde slajdu|samostatný)", l)).strip("\n")
            sep = "\n\n\n" if x.lstrip("# ").startswith(("def ", "class ")) or last else "\n"
            g += ("\n\n\n" if g else "") + x if sep == "\n\n\n" else ("\n" if g else "") + x
            last = x.startswith(("def ", "class "))
        full[title] = (g, code)
    return S, D, full, new_code


def write(path):
    t = open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    S, D, full, new_code = build(t)
    for title, a, b in reversed(S):
        if title not in D or title.startswith(KEEP):
            continue
        m, button, what, code = D[title]
        g, _ = full[title]
        code = re.sub(r"^#[^\n]*(používa|zo slajdu|zo snímky|v kóde slajdu)[^\n]*\n+", "", code, flags=re.M)
        panes = ([("Príprava", g, " .gen")] if g else []) + [(n, x, "") for n, x in tabs_of(code)]
        x = f'<details class="code-drawer"><summary>{button}</summary>\n\n' + (f"::: {{.drawer-what}}\n{what}\n:::\n\n" if what else "")
        for n, c, k in panes:
            x += f'::: {{.code-tab{k} data-name="{n}"}}\n```{{.python}}\n{c.strip(chr(10))}\n```\n:::\n\n'
        x += "</details>"
        s = t[a:b]
        if m:
            s = s[:m.start()] + x + s[m.end():]
        else:
            i = s.index("::: {.notes}") if "::: {.notes}" in s else len(s)
            s = s[:i] + x + "\n\n" + s[i:]
        t = t[:a] + s + t[b:]
    open(path, "w", encoding="utf-8", newline="").write(t)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    path, mode = sys.argv[1:3]
    t = open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    if mode == "write":
        write(path)
    else:
        S, D, full, nc = build(t)
        if mode == "analyse":
            for x in sorted({(a, b, c, tuple(d)) for a, b, c, d in ISSUES}, key=str):
                print(x)
            print(len(full), "drawers", len(nc.NEW), "new")
        else:
            os.makedirs(sys.argv[3], exist_ok=True)
            for k, (title, (g, c)) in enumerate(full.items()):
                open(os.path.join(sys.argv[3], f"{k:03d}.py"), "w", encoding="utf-8").write(f"# {title}\n{g}\n\n\n{c}\n")
