"""Check what the offline viewer presents, separately from the saved HTML fixture."""

import base64
import json
import re
import unittest
from pathlib import Path

from evalgallerybake import bake

ROOT = Path(__file__).resolve().parents[1] / "examples"


class OfflineViews(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT / "sizes.json").read_text(encoding="utf8"))

    def test_switching_views_keeps_one_copy_of_every_figure(self):
        page = bake(self.spec, ROOT)
        for control in ("inspect", "compare"):
            self.assertEqual(page.count(f'id="{control}"'), 1)
            self.assertEqual(page.count(f'for="{control}"'), 1)
        self.assertNotIn("<script", page)
        self.assertNotIn('href="#ranking"', page)
        images = re.findall(r'src="data:image/png;base64,([^"]+)"', page)
        expected = [(ROOT / item["image"]).read_bytes() for item in self.spec["items"]]
        self.assertEqual([base64.b64decode(x, validate=True) for x in images], expected)
        for item in self.spec["items"]:
            for label, value in item["metrics"].items():
                self.assertIn(f"<dt>{label}</dt><dd>{value}</dd>", page)

    def test_only_checked_pins_get_a_match_label(self):
        del self.spec["items"][0]["sha256"]
        page = bake(self.spec, ROOT, rank_by="image_bytes")
        first, second = page.split('id="card-2"')
        self.assertNotIn("Pin matched", first)
        self.assertIn("Pin matched", second)
        self.assertEqual(page.count('href="#ranking"'), 2)
        self.assertEqual(page.count('id="ranking"'), 1)

    def test_single_figure_has_no_layout_switch_and_keeps_an_accessible_name(self):
        item = dict(self.spec["items"][0], caption="", title="")
        page = bake({"title": "", "items": [item]}, ROOT, rank_by="image_bytes")
        self.assertIn('alt="Card 1"', page)
        self.assertIn("<h1>Evaluation gallery</h1>", page)
        self.assertIn(">1 figure<", page)
        self.assertNotIn('type="radio"', page)
        self.assertNotIn(">1 figures<", page)

    def test_untrusted_labels_cannot_create_controls_or_resources(self):
        text = '"><script src="https://invalid.test"></script>'
        item = dict(self.spec["items"][0], caption=text, title=text, metrics={text: 1})
        page = bake({"title": text, "items": [item]}, ROOT, rank_by=text)
        self.assertNotIn("<script", page)
        self.assertEqual(page.count("<img "), 1)
        self.assertIn("&lt;script", page)
