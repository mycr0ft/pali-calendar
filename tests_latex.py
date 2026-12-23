#!/usr/bin/env python3
"""Gate for the LaTeX calendars: the Sinhala switch and the month grids.

The generator is run with --no-compile, so this needs no TeX installation and
can ride in CI. It checks that the default sheet carries the Sinhala script
and its font, that --no-sinhala removes both while keeping the Latin-script
month name, and that the twelve month grids and the poya table are all there.

    .venv/bin/python tests_latex.py
"""

import os
import re
import subprocess
import sys
import tempfile

_cfg = os.path.join(tempfile.mkdtemp(), "sites.json")
with open(_cfg, "w", encoding="utf-8") as _fh:
    _fh.write("{}")
os.environ["PALI_SITES"] = _cfg

ROOT = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(ROOT, "tools", "latex_calendar.py")
SINHALA = re.compile(r"[\u0d80-\u0dff]")


def build(out, name, *extra):
    proc = subprocess.run(
        [sys.executable, TOOL, "2027", "--site", "colombo", "--out", out,
         "--name", name, "--no-compile"] + list(extra),
        cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        return None, proc.stderr[-800:]
    path = os.path.join(out, name + ".tex")
    with open(path, encoding="utf-8") as fh:
        return fh.read(), proc.stdout


def main():
    checks = 0
    fails = []

    def check(cond, msg):
        nonlocal checks
        checks += 1
        if not cond:
            fails.append(msg)

    out = tempfile.mkdtemp()

    plain, said = build(out, "plain", "--no-sinhala")
    check(plain is not None, "the generator failed: %s" % said)
    full, said_full = build(out, "full")
    check(full is not None, "the default build failed: %s" % said_full)
    check("12 month grids" in said_full.strip(),
          "a full year did not report twelve month grids: %r"
          % said_full.strip()[-120:])
    if plain is None or full is None:
        print("%d checks, %d failures" % (checks, len(fails)))
        for f in fails:
            print("  FAIL %s" % f)
        return 1

    # --no-sinhala drops the script and the font that draws it.
    check(not SINHALA.search(plain), "--no-sinhala left Sinhala codepoints behind")
    check("sinhalafont" not in plain, "--no-sinhala left the Sinhala font behind")
    # ... but not the name an English reader meets on the page.
    check(re.search(r"\\monname\{[^}]*Vesak", plain) or "Vesak" in plain,
          "--no-sinhala dropped the romanised month name as well")

    # The default sheet keeps both, so existing calendars rebuild unchanged.
    check(SINHALA.search(full) is not None, "the default build has no Sinhala")
    check("sinhalafont" in full, "the default build has no Sinhala font")

    # Layout: twelve month grids, a poya table, and no stray underlines.
    for label, tex in (("plain", plain), ("full", full)):
        grids = len(re.findall(r"\\monthrow\{", tex))
        check(grids == 6, "%s has %d month rows, want 6 (12 months)"
              % (label, grids))
        check("Poya days in 2027" in tex, "%s has no poya table" % label)
        check(tex.count("\\begin{tabular}") >= 2,
              "%s has no grid for the month or the poya table" % label)
        check(not re.search(r"(?<!\\)_(?![a-zA-Z])", tex),
              "%s has an unescaped underscore" % label)
        check("\u2014" not in tex, "%s carries an em-dash" % label)

    # A single month, which is what the remainder of a year becomes.
    single, said = build(out, "single", "--from-date", "2027-12-01")
    check(single is not None, "the single-month build failed: %s" % said)
    check("1 month grids" in said.strip(),
          "a December start did not collapse to one month: %r"
          % said.strip()[-120:])

    print("%d checks, %d failures" % (checks, len(fails)))
    for f in fails:
        print("  FAIL %s" % f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
