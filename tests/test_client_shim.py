"""Regression: ilink-client shim must hop into the venv.

A venv python is usually a symlink to the system python, so comparing
realpath(sys.executable) wrongly concluded "already in venv" and media
decryption failed with missing cryptography (found live 2026-12-13).
The shim must compare sys.prefix against the venv directory instead.
"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class ClientShimTest(unittest.TestCase):
    def test_shim_compares_prefix_not_executable_realpath(self):
        src = (ROOT / "ilink-client.py").read_text()
        self.assertIn("realpath(sys.prefix)", src)
        code = [ln for ln in src.splitlines() if not ln.lstrip().startswith("#")]
        self.assertFalse(any("realpath(sys.executable)" in ln for ln in code))


if __name__ == "__main__":
    unittest.main()
