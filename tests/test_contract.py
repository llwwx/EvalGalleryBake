"""End-to-end CLI checks and edge cases for evalgallerybake."""

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evalgallerybake import bake, main

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def cli(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, str(ROOT / "evalgallerybake.py"), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


class TestCLI(unittest.TestCase):
    def test_version_and_module_entry(self):
        direct = cli("--version")
        module = subprocess.run(
            [sys.executable, "-m", "evalgallerybake", "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf8",
            timeout=60,
        )
        for result in (direct, module):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "evalgallerybake 0.1.0")

    def test_usage_error(self):
        result = cli("--invalid-option")
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage:", result.stderr.lower())

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def manifest(self):
        return json.loads((EXAMPLES / "manifest.json").read_text(encoding="utf8"))

    def test_saved_html_and_metadata(self):
        manifest = self.manifest()
        page = bake(manifest, EXAMPLES)
        fixture = json.loads((EXAMPLES / "integration-receipt.json").read_text(encoding="utf8"))[
            "details"
        ]
        self.assertEqual(page.encode(), (EXAMPLES / "gallery.html").read_bytes())
        self.assertEqual(hashlib.sha256(page.encode()).hexdigest(), fixture["sha256"])
        self.assertEqual(page.count("<article>"), fixture["cards"])
        self.assertLess(page.index("Spectral continuum"), page.index("Tiling planner"))
        for item in manifest["items"]:
            self.assertIn(hashlib.sha256((EXAMPLES / item["image"]).read_bytes()).hexdigest(), page)

    def test_shape_and_metric_validation(self):
        entry = self.manifest()["items"][0]
        for obj in (
            [],
            {},
            {"title": 1, "items": [entry]},
            {"title": "A", "items": []},
            {"title": "A", "items": [None]},
            {"title": "A", "items": [entry] * 41},
        ):
            with self.assertRaises(ValueError):
                bake(obj, EXAMPLES)
        for value in (True, "1", float("nan"), float("inf")):
            bad = dict(entry, metrics={"bad": value})
            with self.assertRaises(ValueError):
                bake({"title": "A", "items": [bad]}, EXAMPLES)
        with self.assertRaises(ValueError):
            bake({"title": "A", "items": [dict(entry, title=None)]}, EXAMPLES)

    def test_signature_size_and_total_limits(self):
        card = dict(title="A", caption="test", image="x.jpg", metrics={})
        p = self.root / "x.jpg"
        limit = 2 * 1024 * 1024
        p.write_bytes(b"\xff\xd8\xff")
        self.assertEqual(
            bake(dict(title="a", items=[card] * 40), self.root).count("data:image/jpeg"), 40
        )
        with p.open("ab") as f:
            f.truncate(limit)
        with self.assertRaisesRegex(ValueError, "total"):
            bake(dict(title="a", items=[card] * 11), self.root)
        with p.open("ab") as f:
            f.truncate(limit + 1)
        with self.assertRaisesRegex(ValueError, "size"):
            bake(dict(title="a", items=[card]), self.root)

    def test_cli_refuses_existing_output(self):
        out = self.root / "gallery.html"
        args = [str(EXAMPLES / "manifest.json"), "--out", str(out)]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(args), 0)
            self.assertEqual(main(args), 2)
        self.assertEqual(out.read_bytes(), (EXAMPLES / "gallery.html").read_bytes())

    def test_strict_json_errors(self):
        file = self.root / "manifest"
        out = self.root / "bad.html"
        for data in ("{", "null", '{"x":1,"x":2}', "Infinity", "NaN", "1e999"):
            file.write_text(data, encoding="utf8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(file), "--out", str(out)]), 2)
        self.assertFalse(out.exists())
