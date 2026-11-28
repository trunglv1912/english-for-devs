"""Tests for product_name."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import product_name
from repo_files import ROOT


def quiet_main(argv):
    with contextlib.redirect_stderr(io.StringIO()):
        return product_name.main(argv)


class ProductNameTest(unittest.TestCase):
    def test_matches_case_insensitive(self):
        self.assertEqual(product_name.matching_lines(b"ok\nWelcome to CLEARLINE\nclearline\n"), [2, 3])

    def test_ignores_binary(self):
        self.assertEqual(product_name.matching_lines(b"\0Clearline"), [])

    def test_flags_file_outside_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "page.tsx")
            path.write_text("<h1>Clearline</h1>\n", encoding="utf-8")
            self.assertEqual(quiet_main([str(path)]), 1)

    def test_clean_file_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "page.tsx")
            path.write_text("<h1>{product.name}</h1>\n", encoding="utf-8")
            self.assertEqual(quiet_main([str(path)]), 0)

    def test_allowlist_is_repo_relative(self):
        for allowed in product_name.ALLOWED:
            self.assertFalse(Path(allowed).is_absolute())
        self.assertIn("apps/web/src/platform/product.ts", product_name.ALLOWED)
        self.assertTrue(ROOT.joinpath("scripts", "lint").is_dir())


if __name__ == "__main__":
    unittest.main()
