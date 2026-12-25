<p align="center">
  <img src="assets/banner.svg" alt="EvalGalleryBake · Evaluation  /  Offline gallery" width="960">
</p>

<h1 align="center">EvalGalleryBake</h1>

<p align="center"><strong>Open the figures and their metrics in one file.</strong></p>

<p align="center"><img src="assets/badges.svg" alt="Python 3.11+ · Dependencies 0 · Version 0.1.0 · Ruff 0.17.8 · License 0BSD" width="629"></p>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="examples/">Examples</a> · <a href="tests/">Tests</a></p>

[Quick start](#quick-start) · [Integration](#integration) · [Data contract](#data-contract) · [CLI reference](#cli-reference) · [Scope and limits](#scope-and-limits) · [Development and verification](#development-and-verification)

## Why EvalGalleryBake?

The bundled gallery pairs a synthetic absorption curve with its peak depth and a tiling plan with its pixel count. Move the generated HTML to another folder and both figures still render offline.

- A reviewer opens a report after its relative image directory was moved.
- A metric table is detached from the corresponding plot.
- A regenerated figure keeps its original filename but changes its bytes.

![Two cards in manifest order](assets/concept.svg)

## Quick start

From the repository root, use Python 3.11+ · standard library only.

Run the command a second time to check overwrite protection. The second call exits `2`. The JSON sample below selects the first card from the complete manifest.

```bash
python -m pip install .
evalgallerybake examples/manifest.json --out gallery.html
```

![Recorded CLI output and exit codes for EvalGalleryBake](assets/demo.svg)

See the [integration receipt](examples/integration-receipt.json) for the original example.

## Integration

Resolve each image relative to the manifest, check the PNG or JPEG signature and byte limits, then embed the image as a Base64 data URI. Cards preserve input order. Captions and metric labels are escaped, and each card includes a SHA-256 disclosure.

```python
import json
from pathlib import Path
from evalgallerybake import bake

root = Path("examples")
spec = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
page = bake(spec, root)
assert page == (root / "gallery.html").read_text(encoding="utf-8")
assert page.count("<article>") == 2
```

[Full manifest](examples/manifest.json) · [Saved HTML](examples/gallery.html) · [Gallery screenshot](assets/gallery.png). Open the generated HTML locally. Run `python evalgallerybake.py examples/manifest.json --out preview.html` directly from source.

After installation, add this step to your workflow.

```yaml
- name: Bake the gallery
  run: python -m evalgallerybake examples/manifest.json --out report.html
```

## Data contract

| Field | Contract |
|---|---|
| `title, items` | One string title and 1–40 cards. Duplicate JSON keys are rejected. |
| `image` | Relative PNG/JPEG path inside the manifest directory. At most 2 MiB per file and 20 MiB across all cards. |
| `title, caption, metrics` | Each card needs text fields and a map of metric names to finite numbers. Booleans are rejected. |
| `HTML` | A standalone page with images, metrics and original image digests. |

```json
{
  "title": "Scientific workflow verification",
  "items": [
    {
      "title": "Spectral continuum",
      "caption": "Synthetic triangular absorption fixture",
      "image": "continuum.png",
      "metrics": {
        "peak_depth": 0.5,
        "absorption_area": 0.75
      }
    }
  ]
}
```

## CLI reference

| Argument | Behavior |
|---|---|
| `manifest` | Input JSON path. |
| `--out FILE` | Create a fresh HTML file, refusing to replace existing files. |
| `--version` | Show the release version. |
| `-h, --help` | List options and usage. |

| Exit | Meaning |
|---|---|
| `0` | Gallery created. |
| `2` | Input invalid, file unavailable, or destination already exists. |

## Scope and limits

Use trusted images. A file signature cannot validate a complete image. The gallery shows the supplied metrics without recalculating them. Encoded images can make the page larger than the inputs.

## Development and verification

Use a fresh environment and a clean `dist/` directory. [CI](.github/workflows/ci.yml) covers Python 3.11 and 3.12 on Linux, Windows and macOS.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

The wheel wildcard above uses Bash. In PowerShell pass the full path to the built wheel.

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/EvalGalleryBake/actions/workflows/ci.yml)

## License

[0BSD](LICENSE)
