import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evalgallerybake import bake, main

ROOT = Path(__file__).resolve().parents[1] / "examples"


class Ranking(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT / "sizes.json").read_text(encoding="utf8"))

    def test_example_uses_real_image_sizes(self):
        for item in self.spec["items"]:
            data = (ROOT / item["image"]).read_bytes()
            self.assertEqual(len(data), item["metrics"]["image_bytes"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"])
        page = bake(self.spec, ROOT, rank_by="image_bytes", lower_is_better=True)
        self.assertLess(page.index('href="#card-2"'), page.index('href="#card-1"'))
        self.assertLess(page.index('id="card-1"'), page.index('id="card-2"'))
        self.assertNotIn("<script", page)

    def test_competition_ranking_and_escaping(self):
        self.spec["items"] = [
            dict(self.spec["items"][0], title=f"item <{i}>", metrics={"<size>": v})
            for i, v in enumerate([3, 3.0, -1])
        ]
        page = bake(self.spec, ROOT, rank_by="<size>")
        self.assertEqual(page.count("<tr><td>1</td>"), 2)
        self.assertIn("<tr><td>3</td>", page)
        self.assertLess(page.index("#card-1"), page.index("#card-2"))
        self.assertIn("item &lt;0&gt;", page)
        self.assertIn("&lt;size&gt;", page)
        self.assertNotIn("<size>", page)

    def test_missing_metric_blocks_file_creation(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            out = Path(tmp) / "output.html"
            for options in (["--rank-by", "tiles"], ["--lower-is-better"]):
                self.assertEqual(main([str(ROOT / "sizes.json"), "--out", str(out), *options]), 2)
                self.assertFalse(out.exists())

    def test_malformed_and_stale_image_pins(self):
        card = self.spec["items"][0]
        card["sha256"] = card["sha256"].upper()
        self.assertIn("<article>", bake(self.spec, ROOT))
        for value in (None, "abc", "0" * 64):
            card["sha256"] = value
            with self.assertRaises(ValueError):
                bake(self.spec, ROOT)

    def test_empty_ranking_key(self):
        with self.assertRaisesRegex(ValueError, "nonempty"):
            bake(self.spec, ROOT, rank_by=" ")
