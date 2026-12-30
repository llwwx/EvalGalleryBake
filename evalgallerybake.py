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
        '<div class="ranking" id="ranking" tabindex="-1"><table>',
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


# Keep the generated CSS on one line so local HTML receipts match across platforms.
_STYLE = " ".join(
    """
    :root{--ink:#191c22;--muted:#555e6a;--line:#dce0e5;--accent:#005fb8;--panel:#fff}
    *{box-sizing:border-box}
    body{margin:0;background:#f5f6f8;color:var(--ink);font:16px/1.45 system-ui,sans-serif;
         font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
    main{width:min(1200px,92%);margin:auto;padding:24px 0 36px}
    a{color:var(--accent);text-underline-offset:.2em}
    a:hover{text-decoration-thickness:2px}
    :focus-visible,input:focus-visible+label{outline:3px solid var(--accent);outline-offset:4px}
    header,footer,.tag,.card-end{display:flex;align-items:center;flex-wrap:wrap;gap:8px 16px}
    header,.card-end{justify-content:space-between}
    header{padding-bottom:16px;border-bottom:1px solid var(--line);font-size:.88rem}
    .tag{gap:10px;font-weight:650}
    .tag::before{content:"";width:23px;height:19px;border:2px solid var(--accent);
                 border-radius:5px;background:linear-gradient(90deg,transparent 47%,var(--accent) 47% 54%,transparent 54%)}
    h1,h2,p,dl{margin:0}
    h1{margin:24px 0;font-size:clamp(1.9rem,4vw,2.85rem);line-height:1.08;letter-spacing:-.035em}
    .views{display:flex;flex-wrap:wrap;align-items:center;justify-content:center}
    .switch{position:absolute;opacity:0;width:1px;height:1px}
    label{padding:9px 22px;background:#e4e7ec;cursor:pointer;font-size:.9rem;font-weight:600}
    label:first-of-type{border-radius:24px 0 0 24px}
    label:last-of-type{border-radius:0 24px 24px 0}
    :checked+label{background:var(--ink);color:var(--panel)}
    label:hover{text-decoration:underline;text-underline-offset:3px}
    section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));width:100%;gap:22px}
    label+section{margin-top:20px}
    #inspect:checked~section{grid-template-columns:1fr}
    article:only-child{grid-column:1/-1}
    article,.ranking{background:var(--panel);border:1px solid var(--line);border-radius:20px;
                     padding:clamp(14px,2.2vw,24px);min-width:0;scroll-margin-top:18px}
    article{display:flex;flex-direction:column;gap:15px}
    article:target{outline:3px solid var(--accent);outline-offset:3px}
    h2{font-size:1.35rem;letter-spacing:-.02em;line-height:1.25}
    .num{display:block;margin-bottom:5px;font-size:.75rem;font-weight:650;color:var(--accent);
         letter-spacing:.075em;text-transform:uppercase}
    img{display:block;width:100%;height:auto}
    p,summary,dt,footer,header span{color:var(--muted)}
    p{font-size:.95rem}
    dl{margin-top:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,135px),1fr));gap:12px}
    dt{font-size:.9rem}
    dd{margin:3px 0 0;font-weight:650;font-size:1.55rem;letter-spacing:-.025em}
    .card-end{border-top:1px solid var(--line);padding-top:12px;font-size:.88rem}
    details{min-width:0}
    summary{cursor:pointer;padding:4px 0}
    summary:hover{color:var(--accent)}
    code{font-size:.85rem;user-select:all}
    footer{margin-top:24px;font-size:.88rem}
    @media(max-width:759px){
        section{grid-template-columns:1fr;gap:16px}
        label,.switch{display:none}
        label+section{margin:0}
    }
    @media print{
        body{background:white}
        main{width:100%;padding:0}
        label,.switch,header a,.card-end a{display:none}
        section{display:block}
        article,tr{break-inside:avoid}
        article{margin-bottom:16px}
    }
    """.split()
)

_RANK_STYLE = " ".join(
    """
    .ranking{margin-bottom:22px;padding-block:16px}
    table{width:100%;border-collapse:collapse;table-layout:fixed;text-align:left}
    caption{text-align:left;font-size:1.05rem;font-weight:650;padding-bottom:10px}
    th,td{padding:9px 4px;border-top:1px solid var(--line)}
    th:first-child{width:4rem}
    td:last-child,th:last-child{text-align:right;width:25%}
    th{font-weight:600}
    thead{font-size:.84rem;color:var(--muted)}
    tbody tr:hover,tbody tr:focus-within{background:#edf5ff}
    """.split()
)


def _view_controls():
    """Switch layouts with native keyboard controls and no scripts."""
    return (
        '<input class="switch" type="radio" name="layout" id="compare" checked>'
        '<label for="compare">Side by side</label>'
        '<input class="switch" type="radio" name="layout" id="inspect">'
        '<label for="inspect">Full width</label>'
    )


def _card(item, index, kind, data, digest, ranked):
    title = html.escape(item["title"]) or f"Card {index}"
    caption = html.escape(item["caption"])
    metrics = "".join(
        f"<div><dt>{html.escape(str(k))}</dt><dd>{html.escape(str(v))}</dd></div>"
        for k, v in item["metrics"].items()
    )
    anchor = f' id="card-{index}" tabindex="-1"' if ranked else ""
    back = '<a href="#ranking">Back to ranking</a>' if ranked else ""
    checked = " · Pin matched" if "sha256" in item else ""
    image = base64.b64encode(data).decode()
    return (
        f'<article{anchor}><h2><span class="num">Figure {index:02}</span>{title}</h2>'
        f'<img src="data:image/{kind};base64,{image}" alt="{caption or title}">'
        f"<p>{caption}</p><dl>{metrics}</dl>"
        '<div class="card-end"><details>'
        f"<summary>Image SHA256{checked}</summary><code>{digest}</code></details>"
        f"{back}</div></article>"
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
        cards.append(_card(item, len(cards) + 1, kind, data, digest, bool(rank_by)))
    ranking = _ranking(items, rank_by, lower_is_better) if rank_by else ""
    count = f"{len(cards)} figures" if len(cards) > 1 else "1 figure"
    controls = _view_controls() if len(cards) > 1 else ""
    title = esc(title) or "Evaluation gallery"
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{title}</title><style>{_STYLE}{_RANK_STYLE if rank_by else ''}</style>"
        '</head><body><main><header><strong class="tag">Offline gallery</strong>'
        f'<span>{count}</span><a href="#figures">Skip to figures</a></header>'
        f'<h1>{title}</h1>{ranking}<div class="views">{controls}'
        f'<section id="figures" aria-label="Figures" tabindex="-1">{"".join(cards)}</section></div>'
        "<footer>Generated locally. Supplied metrics are not independently verified.</footer>"
        "</main></body></html>"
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
