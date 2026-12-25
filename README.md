# EvalGalleryBake

> Bake an immutable self-contained evaluation gallery from trusted local PNG/JPEG outputs.

![Actual verification receipt](assets/demo.svg)

![Actual generated offline gallery](assets/gallery.png)

[中文说明](README.zh-CN.md) · [Tests](tests/) · [License](LICENSE)

## Install

Python 3.11+.

```sh
python -m pip install .
```

## Use

Manifest JSON: {title, items:[{title,caption,image,metrics:{name:number}}]}. Run `evalgallerybake manifest.json --out gallery.html`. Image paths relative to the manifest. Embeds image bytes and their SHA256, sortable order is input order; each card displays metrics. Open the HTML locally.

## Scope and limits

PNG/JPEG signature check, not full image validation. Maximum 2 MiB/image, 20 MiB total, 40 items. No external references, JS, or HTML markup from user strings, no overwrite. No verification that the reported metric matches the plot.

## Verification

```sh
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```



License: 0BSD.

See [actual local integration receipt](examples/integration-receipt.json).
