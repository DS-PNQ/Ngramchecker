"""Checks the built paper (run in research/paper after pdflatex): no undefined reference or citation, no "??" and no unresolved marker in the PDF,
and every table and figure within MAX pages of the first reference to it. One tall table can push all later ones to the end of the document
without any LaTeX warning; that happened once. usage: python figures/check_floats.py [main]"""
import re, subprocess, sys

MAX, name = 4, sys.argv[1] if len(sys.argv) > 1 else "main"; bad = 0
log = open(name + ".log", encoding="utf-8", errors="replace").read()
for w in ("undefined", "multiply defined", "Overfull \\hbox", "\n! "):
    n = log.count(w); bad += n; print(f"{n:3d}  {w.strip()!r} in the log") if n else None
aux = open(name + ".aux", encoding="utf-8", errors="replace").read(); page = {a: (n, int(p)) for a, n, p in re.findall(r"\\newlabel\{((?:tab|fig):[^}]*)\}\{\{([^}]*)\}\{(\d+)\}", aux)}
text = subprocess.run(["pdftotext", "-layout", name + ".pdf", "-"], capture_output=True).stdout.decode("utf-8", "replace").split("\f")
for a, (n, p) in page.items():
    kind = "Table" if a.startswith("tab") else "Figure"; use = [i + 1 for i, t in enumerate(text) if re.search(rf"{kind}\s+{n}(?![\d:])", t)]
    if not use:
        print(f"{kind} {n} ({a}) is never referred to"); bad += 1
    elif min(abs(p - u) for u in use) > MAX:
        print(f"{kind} {n} ({a}) is on page {p}, referred to on {use}"); bad += 1
for i, t in enumerate(text):
    for m in re.finditer(r"\?\?|@@|TODO|XXX", t):
        print(f"page {i + 1}: {t[max(0, m.start() - 40):m.end() + 20]!r}"); bad += 1
print("problems:", bad); sys.exit(bad > 0)
