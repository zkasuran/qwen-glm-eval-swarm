#!/usr/bin/env python3
"""A rewritten module of the same size can run as the OLD code: Python trusts a cached .pyc when the source mtime (whole seconds)
and the source size match. Standard library only. Prints the exit code of two unittest runs per mode: first the broken module, then the fixed one."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

FIXED = "def leap_year(year):\n    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)\n"
BROKEN = FIXED.replace("!=", "==")          # one character class swapped: the same size in bytes
TEST = ("import unittest\nfrom leap import leap_year\n\n\nclass T(unittest.TestCase):\n"
        "    def test_1900(self):\n        self.assertFalse(leap_year(1900))\n"
        "    def test_2024(self):\n        self.assertTrue(leap_year(2024))\n")
assert len(BROKEN) == len(FIXED)


def run(flags):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "leap_test.py").write_text(TEST)
        out = []
        for label, code in (("broken", BROKEN), ("fixed", FIXED)):
            (d / "leap.py").write_text(code)
            os.utime(d / "leap.py", (1_700_000_000, 1_700_000_000))   # the same second on every machine
            r = subprocess.run([sys.executable, *flags, "-m", "unittest", "leap_test"], cwd=d, capture_output=True, text=True)
            out.append(f"{label} module -> exit {r.returncode}")
        return out


print(f"python {sys.version.split()[0]}")
for flags in ([], ["-B"]):
    print(f"python3 {' '.join(flags) or '(default)'}: " + ", ".join(run(flags)))
