#!/usr/bin/env python3
"""Launcher: run ilink.py under the repo venv python (has cryptography).

Hook scripts call `python3 "$ILINK_CLIENT" ...` with the system python,
which may lack cryptography. This shim hops into .venv when present.
It only ever executes the sibling ilink.py in this repository."""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VENV_PY = os.path.join(HERE, ".venv", "bin", "python")
REAL = os.path.join(HERE, "ilink.py")

# NOTE: compare sys.prefix, not realpath(sys.executable): a venv python is
# usually a symlink to the system python, so realpaths match and the hop
# would be skipped, losing venv site-packages (cryptography). Real bug
# found 2026-12-13 when an inbound image could not be decrypted.
VENV_DIR = os.path.join(HERE, ".venv")
if os.path.exists(VENV_PY) and \
        os.path.realpath(sys.prefix) != os.path.realpath(VENV_DIR):
    os.execv(VENV_PY, [VENV_PY, REAL] + sys.argv[1:])

sys.argv = [REAL] + sys.argv[1:]
runpy.run_path(REAL, run_name="__main__")
