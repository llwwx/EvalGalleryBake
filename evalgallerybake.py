import argparse
import base64
import hashlib
import html
import json
import math
from pathlib import Path


def bake(manifest, root):
    def esc(x):
        return html.escape(str(x), quote=True)

    if not isinstance(manifest, dict):
        raise ValueError("manifest object required")
    title = manifest.get("title")
    items = manifest.get("items")
    if not isinstance(title, str) or not isinstance(items, list) or not 1 <= len(items) <= 40:
        raise ValueError("invalid gallery")
    root = Path(root).resolve()
    cards = []
    total = 0
    for item in items:
        if (
            not isinstance(item, dict)
            or not {"title", "caption", "image", "metrics"} <= item.keys()
        ):
            raise ValueError("each card needs title, caption, image and metrics")
        name = item["image"]
        if (
            not isinstance(name, str)
            or not name
            or "\\" in name
            or ":" in name
            or name.startswith("/")
            or any(x in ("", ".", "..") for x in name.split("/"))
        ):
            raise ValueError("relative image path required")
        p = (root / name).resolve()
        if not p.is_relative_to(root) or not p.is_file() or p.stat().st_size > 2 * 1024 * 1024:
            raise ValueError("unsafe image or size")
        with p.open("rb") as source:
            data = source.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024:
            raise ValueError("image grew beyond size limit")
        total += len(data)
        if total > 20 * 1024 * 1024:
            raise ValueError("total image limit")
        kind = (
            "png"
            if data.startswith(b"\x89PNG\r\n\x1a\n")
            else "jpeg"
            if data.startswith(b"\xff\xd8\xff")
            else None
        )
        if kind is None:
            raise ValueError("only PNG/JPEG")
        metrics = item["metrics"]
        if not isinstance(metrics, dict) or any(
            isinstance(v, bool)
            or not isinstance(v, (int, float))
            or (isinstance(v, float) and not math.isfinite(v))
            for v in metrics.values()
        ):
            raise ValueError("numeric metrics required")
        if not isinstance(item["title"], str) or not isinstance(item["caption"], str):
            raise ValueError("text required")
        chips = "".join(
            f'<div class="metric"><small>{esc(k)}</small><b>{esc(v)}</b></div>'
            for k, v in metrics.items()
        )
        cards.append(
            f'<article><h2>{esc(item["title"])}</h2><img src="data:image/{kind};base64,{base64.b64encode(data).decode()}" alt="{esc(item["caption"])}"><p>{esc(item["caption"])}</p><div class="metrics">{chips}</div><details><summary>Image SHA256</summary><code>{hashlib.sha256(data).hexdigest()}</code></details></article>'
        )
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'
        + esc(title)
        + "</title><style>body{font:16px system-ui;background:#101827;color:#e9f2ff;margin:0}main{max-width:1300px;margin:auto;padding:24px}h1{font-size:clamp(26px,5vw,48px)}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:18px}article{min-width:0;background:#1a2a40;padding:18px;border:1px solid #405674;border-radius:14px}img{width:100%;height:auto;border-radius:8px;background:white}p{color:#bbcee0}.metrics{display:flex;flex-wrap:wrap;gap:8px}.metric{flex:1;background:#132137;border-radius:8px;padding:10px;overflow-wrap:anywhere}small,b{display:block}b{font-size:22px;color:#7ce0cb}details{margin-top:12px}code{overflow-wrap:anywhere}</style><main><p>OFFLINE / EVALUATION GALLERY</p><h1>"
        + esc(title)
        + "</h1><section>"
        + "".join(cards)
        + "</section><p>Generated locally. Supplied metrics are not independently verified.</p></main></html>"
    )


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _finite_number(token):
    import math

    value = float(token)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON number")
    return value


def _read_json(text):

    return json.loads(
        text,
        object_pairs_hook=_unique_object,
        parse_constant=_finite_number,
        parse_float=_finite_number,
    )


def main(argv=None):
    a = argparse.ArgumentParser(
        description="Bake an immutable self-contained evaluation gallery from trusted local PNG/JPEG outputs."
    )
    a.add_argument("--version", action="version", version="evalgallerybake 0.1.0")
    a.add_argument("manifest", type=Path)
    a.add_argument("--out", required=True, type=Path)
    ns = a.parse_args(argv)
    try:
        page = bake(_read_json(ns.manifest.read_text(encoding="utf8")), ns.manifest.parent)
        with ns.out.open("x", encoding="utf8") as f:
            f.write(page)
        print("wrote gallery")
        return 0
    except FileExistsError:
        print("input error: output already exists")
        return 2
    except (ValueError, OSError, RecursionError) as e:
        print("input error:", e)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
