import base64
import tempfile
import unittest
from pathlib import Path

from evalgallerybake import bake

PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aB1sAAAAASUVORK5CYII="


class TestGallery(unittest.TestCase):
    def test_embed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "x.png").write_bytes(base64.b64decode(PNG))
            m = {
                "title": "<run>",
                "items": [
                    {
                        "title": "one",
                        "caption": "<script>x</script>",
                        "image": "x.png",
                        "metrics": {"OA": 0.92},
                    }
                ],
            }
            h = bake(m, p)
            self.assertIn("data:image/png;base64," + PNG, h)
            self.assertIn("&lt;script&gt;", h)
            self.assertNotIn("<script>", h)
            self.assertIn("0.92", h)
            m["items"][0]["image"] = "../x.png"
            with self.assertRaises(ValueError):
                bake(m, p)

    def test_bad_signature(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "x.png").write_bytes(b"not PNG")
            with self.assertRaises(ValueError):
                bake(
                    {
                        "title": "x",
                        "items": [{"title": "x", "caption": "x", "image": "x.png", "metrics": {}}],
                    },
                    p,
                )
