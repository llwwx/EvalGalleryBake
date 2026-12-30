import argparse
import base64
import hashlib
import html
import json
import math
import re
from pathlib import Path


def _ranking(items, metric, lower):
    """Rank entries without changing their display order or hiding tied results."""
    rows = []
    for index, item in enumerate(items, 1):
        if metric not in item["metrics"]:
            raise ValueError(f"missing ranking metric on card {index}")
        rows.append((item["metrics"][metric], index, item["title"]))
    rows.sort(key=lambda row: row[0], reverse=not lower)
    direction = "Lower first" if lower else "Higher first"
    out = [
        '<div class="ranking"><table>',
        f"<caption>{html.escape(metric)} · {direction}</caption>",
        '<thead><tr><th scope="col">Rank</th><th scope="col">Card</th><th scope="col">Value</th></tr></thead><tbody>',
    ]
    rank = 0
    previous = None
    for place, (value, index, title) in enumerate(rows, 1):
        if previous != value:
            rank = place
        previous = value
        out.append(
            f'<tr><td>{rank}</td><th scope="row"><a href="#card-{index}">{html.escape(title) or f"Card {index}"}</a></th><td>{value}</td></tr>'
        )
    return "".join(out) + "</tbody></table></div>"


_RANK_STYLE = (
    ".ranking{margin:0 0 26px;overflow:auto;border-radius:12px;background:#1a2a40}"
    "table{width:100%;border-collapse:collapse;text-align:left;font-variant-numeric:tabular-nums}"
    "caption{padding:14px;text-align:left;font-weight:700;background:#132137;color:#7ce0cb}"
    "th,td{padding:10px 14px;border-top:1px solid #405674}td:last-child,th:last-child{text-align:right}"
    "a{color:#d6e6ff;text-underline-offset:.2em}article:target{outline:3px solid #7ce0cb}"
    "h1,h2,caption,th,p{overflow-wrap:anywhere}"
)


def bake(manifest, root, *, rank_by=None, lower_is_better=False):
    def esc(x):
        return html.escape(str(x), quote=True)

    if not isinstance(manifest, dict):
        raise ValueError("manifest object required")
    title = manifest.get("title")
    items = manifest.get("items")
    if not isinstance(title, str) or not isinstance(items, list) or not 1 <= len(items) <= 40:
        raise ValueError("invalid gallery")
    if rank_by is not None and (not isinstance(rank_by, str) or not rank_by.strip()):
        raise ValueError("nonempty ranking metric required")
    if lower_is_better and rank_by is None:
        raise ValueError("--lower-is-better requires --rank-by")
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
        digest = hashlib.sha256(data).hexdigest()
        if "sha256" in item:
            pin = item["sha256"]
            if not isinstance(pin, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", pin):
                raise ValueError("expected sha256 must be 64 hex digits")
            if digest != pin.lower():
                raise ValueError(f"image digest mismatch on card {len(cards) + 1}")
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
        anchor = f' id="card-{len(cards) + 1}"' if rank_by else ""
        cards.append(
            f'<article{anchor}><h2>{esc(item["title"])}</h2><img src="data:image/{kind};base64,{base64.b64encode(data).decode()}" alt="{esc(item["caption"])}"><p>{esc(item["caption"])}</p><div class="metrics">{chips}</div><details><summary>Image SHA256</summary><code>{digest}</code></details></article>'
        )
    ranking = _ranking(items, rank_by, lower_is_better) if rank_by else ""
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'
        + esc(title)
        + "</title><style>body{font:16px system-ui;background:#101827;color:#e9f2ff;margin:0}main{max-width:1300px;margin:auto;padding:24px}h1{font-size:clamp(26px,5vw,48px)}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:18px}article{min-width:0;background:#1a2a40;padding:18px;border:1px solid #405674;border-radius:14px}img{width:100%;height:auto;border-radius:8px;background:white}p{color:#bbcee0}.metrics{display:flex;flex-wrap:wrap;gap:8px}.metric{flex:1;background:#132137;border-radius:8px;padding:10px;overflow-wrap:anywhere}small,b{display:block}b{font-size:22px;color:#7ce0cb}details{margin-top:12px}code{overflow-wrap:anywhere}"
        + (_RANK_STYLE if rank_by else "")
        + "</style><main><p>OFFLINE / EVALUATION GALLERY</p><h1>"
        + esc(title)
        + "</h1>"
        + ranking
        + "<section>"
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
    a.add_argument(
        "--rank-by",
        metavar="METRIC",
        help="Rank all cards by a common numeric metric, highest first",
    )
    a.add_argument(
        "--lower-is-better", action="store_true", help="Rank smaller metric values first"
    )
    a.add_argument("--out", required=True, type=Path)
    ns = a.parse_args(argv)
    try:
        manifest = _read_json(ns.manifest.read_text(encoding="utf8"))
        page = bake(
            manifest, ns.manifest.parent, rank_by=ns.rank_by, lower_is_better=ns.lower_is_better
        )
        with ns.out.open("x", encoding="utf8") as f:
            f.write(page)
        print("wrote gallery")
        if ns.rank_by:
            order = "lower" if ns.lower_is_better else "higher"
            print(f"ranked {len(manifest['items'])} cards by {ns.rank_by} ({order} first)")
        return 0
    except FileExistsError:
        print("input error: output already exists")
        return 2
    except (ValueError, OSError, RecursionError) as e:
        print("input error:", e)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
