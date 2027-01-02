"""Render a week of OVRO carousels to PNG.

Usage: python3 -I generator/render.py weeks/<WEEK>/content.json
Writes weeks/<WEEK>/slides/D<day>-<n>.png (1080x1350) next to content.json.
"""
import html, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
FONTS = ROOT / "fonts"
M, D, G, BG, W, INK = "#45D3A6", "#2A5C4E", "#8FB3A7", "#16241F", "#FFFFFF", "#0A0F0E"
COL = {"mint": M, "dark": D, "grey": G, "white": W}
e = html.escape


# ---------- cover visuals (SVG card 888x320) ----------
def T(x, y, s, txt, fill=G, anchor="start", w=700, ls=2):
    return (f'<text x="{x}" y="{y}" font-family="Inter, sans-serif" font-size="{s}" font-weight="{w}" '
            f'letter-spacing="{ls}" fill="{fill}" text-anchor="{anchor}">{e(str(txt))}</text>')


def card(label, inner, aria):
    return (f'<svg role="img" aria-label="{e(aria)}" width="888" height="320" viewBox="0 0 888 320" '
            f'xmlns="http://www.w3.org/2000/svg" style="display:block">'
            f'<rect x="1" y="1" width="886" height="318" rx="28" fill="#0F1A17" stroke="#1C3A32" stroke-width="2"/>'
            f'{T(32, 52, 20, label)}{inner}</svg>')


def legend(items):
    s, x = "", 856
    for name, color, dashed in reversed(items):
        w = 22 + len(name) * 11
        x -= w
        dash = ' stroke-dasharray="8 6"' if dashed else ""
        s += f'<line x1="{x}" y1="45" x2="{x+18}" y2="45" stroke="{color}" stroke-width="6"{dash}/>' + T(x + 26, 52, 16, name, W, ls=1)
        x -= 24
    return s


def v_bars(v):
    vals, labels = v["values"], v["labels"]
    hi = set(v.get("highlight", []))
    n = len(vals); top, base = 100, 270
    mx = max(vals); mn = min(0, min(vals))
    slot = 824 / n; bw = min(96, slot * 0.7)
    s = ""
    for i, (val, lab) in enumerate(zip(vals, labels)):
        h = (val - mn) / (mx - mn) * (base - top) if mx != mn else base - top
        x = 32 + i * slot + (slot - bw) / 2
        c = M if (not hi or i in hi) else D
        s += f'<rect x="{x:.0f}" y="{base-h:.0f}" width="{bw:.0f}" height="{max(h,4):.0f}" rx="8" fill="{c}"/>'
        if v.get("showValues", True):
            s += T(x + bw / 2, base - h - 10, 20, f'{val}{v.get("suffix","")}', W, "middle", ls=0)
        s += T(x + bw / 2, 298, 15, lab, G, "middle", ls=1)
    return card(v["label"], s, v.get("alt", v["label"]))


def v_lines(v):
    xl = v["xlabels"]; n = len(xl); top, base = 90, 260
    allv = [y for sr in v["series"] for y in sr["values"]]
    mx, mn = max(allv), min(allv)
    xs = [70 + i * (750 / max(n - 1, 1)) for i in range(n)]
    s = ""
    for sr in v["series"]:
        col = COL.get(sr.get("color", "mint"), M)
        ys = [base - (y - mn) / ((mx - mn) or 1) * (base - top) for y in sr["values"]]
        if v.get("invert"):
            ys = [top + base - y for y in ys]
        dash = ' stroke-dasharray="12 8"' if sr.get("style") == "dashed" else ""
        pts = " ".join(f"{x:.0f},{y:.0f}" for x, y in zip(xs, ys))
        s += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"{dash}/>'
    for x, lab in zip(xs, xl):
        s += T(x, 300, 15, lab, G, "middle", ls=0)
    if v.get("topNote"):
        s += T(32, 84, 14, v["topNote"], G, ls=1)
    if v.get("bottomNote"):
        s += T(32, 276, 14, v["bottomNote"], G, ls=1)
    s += legend([(sr["name"], COL.get(sr.get("color", "mint"), M), sr.get("style") == "dashed") for sr in v["series"]])
    return card(v["label"], s, v.get("alt", v["label"]))


def v_list(v):
    rows = v["rows"][:4]; hi = v.get("highlight", -1); s = ""
    for i, row in enumerate(rows):
        y = 82 + i * 56; on = i == hi
        c = INK if on else W
        s += f'<rect x="32" y="{y}" width="824" height="46" rx="12" fill="{M if on else BG}"/>'
        s += T(64, y + 31, 22, row[0], c, "middle", ls=0) + T(100, y + 31, 22, row[1], c, ls=2)
        if len(row) > 2:
            s += T(830, y + 31, 22, row[2], c, "end", ls=0)
    return card(v["label"], s, v.get("alt", v["label"]))


def v_blocks(v):
    items = v["items"]; n = len(items); gap = 8; w = (824 - gap * (n - 1)) / n; s = ""
    for i, it in enumerate(items):
        x = 32 + i * (w + gap); st = it.get("style", "plain"); txt = it.get("text", "")
        if st == "fill":
            s += f'<rect x="{x:.1f}" y="110" width="{w:.1f}" height="120" rx="10" fill="{M}"/>' + T(x + w / 2, 178, 18, txt, INK, "middle", ls=0)
        elif st == "white":
            s += f'<rect x="{x:.1f}" y="110" width="{w:.1f}" height="120" rx="10" fill="{W}"/>' + T(x + w / 2, 178, 16, txt, INK, "middle", ls=0)
        elif st == "outline":
            s += f'<rect x="{x+2:.1f}" y="112" width="{w-4:.1f}" height="116" rx="10" fill="none" stroke="{M}" stroke-width="4"/>' + T(x + w / 2, 178, 18, txt, M, "middle", ls=0)
        else:
            s += f'<rect x="{x:.1f}" y="110" width="{w:.1f}" height="120" rx="10" fill="{BG}"/>' + T(x + w / 2, 178, 18, txt, W, "middle", ls=0)
        if it.get("sub"):
            s += T(x + w / 2, 268, 15, it["sub"], G, "middle", ls=0)
    return card(v["label"], s, v.get("alt", v["label"]))


def v_svg(v):
    return card(v["label"], v["svg"], v.get("alt", v["label"]))


def v_hbars(v):
    """Rows of two stacked segments, e.g. output vs energy cost. rows: [[label, a, b]], legend: [nameA, nameB]."""
    rows = v["rows"][:4]; mx = max(r[1] + r[2] for r in rows); s = ""
    x0, w = 300, 556
    for i, (lab, a, b) in enumerate(rows):
        y = 100 + i * 58
        wa, wb = a / mx * w, b / mx * w
        s += T(32, y + 30, 20, lab, W, ls=1)
        s += f'<rect x="{x0}" y="{y}" width="{wa:.0f}" height="42" rx="6" fill="{M}"/>'
        s += f'<rect x="{x0+wa+6:.0f}" y="{y}" width="{max(wb-6,4):.0f}" height="42" rx="6" fill="{D}"/>'
    if v.get("legend"):
        s += legend([(v["legend"][0], M, False), (v["legend"][1], D, False)])
    return card(v["label"], s, v.get("alt", v["label"]))


def v_curve(v):
    """Diminishing-returns style curve. points: list of y 0..1 across x; split: 0..1 x position of a dashed marker."""
    pts = v["points"]; n = len(pts); x0, x1, y0, y1 = 60, 840, 270, 90
    xs = [x0 + i * (x1 - x0) / (n - 1) for i in range(n)]
    ys = [y0 - p * (y0 - y1) for p in pts]
    s = ""
    if "split" in v:
        sx = x0 + v["split"] * (x1 - x0)
        s += f'<rect x="{x0}" y="{y1-10}" width="{sx-x0:.0f}" height="{y0-y1+10}" fill="#13221E"/>'
        s += f'<line x1="{sx:.0f}" y1="{y1-10}" x2="{sx:.0f}" y2="{y0}" stroke="{G}" stroke-width="3" stroke-dasharray="8 6"/>'
        if v.get("leftNote"): s += T((x0 + sx) / 2, y1 + 20, 16, v["leftNote"], G, "middle", ls=1)  # top-left: curve is low there
        if v.get("rightNote"): s += T((sx + x1) / 2, y0 - 18, 16, v["rightNote"], M, "middle", ls=1)  # bottom-right: curve is high there
    s += f'<polyline points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in zip(xs, ys))}" fill="none" stroke="{M}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>'
    s += f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="#2A3B36" stroke-width="2"/>'
    s += T(x0, 298, 15, v.get("xLabel", ""), G, ls=1) + T(x1, 298, 15, v.get("yLabel", ""), G, "end", ls=1)
    return card(v["label"], s, v.get("alt", v["label"]))


def v_equation(v):
    """Boxes joined by operators. parts: [text, op, text, op, text]; first box filled."""
    parts = v["parts"]; boxes = parts[0::2]; ops = parts[1::2]
    n = len(boxes); opw = 44; bw = (824 - opw * (n - 1)) / n; s = ""; x = 32
    for i, txt in enumerate(boxes):
        fill = i == 0
        s += (f'<rect x="{x:.0f}" y="120" width="{bw:.0f}" height="110" rx="12" fill="{M if fill else "none"}" '
              f'stroke="{M}" stroke-width="3"/>')
        lines = txt.split("\n")
        for j, ln in enumerate(lines):
            s += T(x + bw / 2, 175 - (len(lines) - 1) * 14 + j * 28, 22, ln, INK if fill else W, "middle", ls=0)
        x += bw
        if i < len(ops):
            s += T(x + opw / 2, 186, 34, ops[i], W, "middle", ls=0)
            x += opw
    if v.get("note"): s += T(32, 290, 18, v["note"], G, ls=1)
    return card(v["label"], s, v.get("alt", v["label"]))


def v_grid(v):
    """Two rows of tiles: items [{head, sub, style}] — e.g. 8 runs with the station after each."""
    items = v["items"]; cols = (len(items) + 1) // 2; gap = 8; w = (824 - gap * (cols - 1)) / cols; h = 96; s = ""
    for i, it in enumerate(items):
        r, c = divmod(i, cols); x = 32 + c * (w + gap); y = 82 + r * (h + 10)
        s += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="10" fill="{BG}"/>'
        s += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="34" rx="10" fill="{M if it.get("style")=="fill" else D}"/>'
        s += T(x + 14, y + 24, 16, it["head"], INK if it.get("style") == "fill" else W, ls=1)
        s += T(x + 14, y + 70, 18, it.get("sub", ""), W, ls=0)
    return card(v["label"], s, v.get("alt", v["label"]))


VIS = {"bars": v_bars, "lines": v_lines, "list": v_list, "blocks": v_blocks, "svg": v_svg,
       "hbars": v_hbars, "curve": v_curve, "equation": v_equation, "grid": v_grid}

# ---------- slides ----------
H = "font-family:Oxanium,sans-serif;font-weight:700;text-transform:uppercase;margin:0"
RING = ('<div aria-hidden="true" style="position:absolute;right:-380px;bottom:-560px;width:1040px;height:1040px;'
        'box-sizing:border-box;border-radius:50%;border:120px solid #11302A;border-top-color:#2FA584;transform:rotate(-30deg)"></div>')
BRAND = ('<div style="display:flex;align-items:center;gap:14px"><div style="width:34px;height:34px;box-sizing:border-box;'
         'border-radius:50%;border:8px solid #45D3A6;border-right-color:#1E5E4D"></div><p style="margin:0;font-family:Oxanium,sans-serif;'
         'font-weight:700;font-size:28px;letter-spacing:8px;color:#fff">OVRO</p></div>')


def slide_html(kind, head, body, visual=None, opts=None):
    opts = opts or {}
    kick = opts.get("kicker")
    if kind == "hook":
        inner = (f'<p style="margin:0;font-size:26px;font-weight:700;letter-spacing:8px;color:{M}">{e(kick or "TRAIN SMART")}</p>'
                 f'<h1 style="{H};color:#fff;font-size:96px;line-height:1.04">{e(head)}</h1>'
                 f'<div style="width:96px;height:6px;background:{M}"></div>'
                 f'<p style="margin:0;font-size:42px;line-height:1.3;font-weight:600;color:#CFE9E0;max-width:860px">{e(body)}</p>')
        extra = ""
        if visual:
            extra += f'<div style="position:absolute;left:96px;bottom:96px;width:888px">{VIS[visual["type"]](visual)}</div>'
        if opts.get("save"):
            extra += f'<p style="position:absolute;left:96px;bottom:40px;margin:0;font-size:24px;font-weight:600;color:#CFE9E0">{e(opts["save"])}</p>'
        extra += f'<p style="position:absolute;right:96px;bottom:40px;margin:0;font-size:24px;font-weight:700;letter-spacing:6px;color:{M}">SWIPE →</p>'
        ring = ""
    elif kind == "cta":
        inner = (f'<h1 style="{H};color:{M};font-size:88px;line-height:1.04">{e(head)}</h1>'
                 f'<p style="margin:0;font-size:42px;line-height:1.3;max-width:880px">{e(body)}</p>'
                 f'<p style="margin:8px 0 0;align-self:flex-start;background:{M};color:{INK};font-family:Oxanium,sans-serif;font-weight:700;'
                 f'font-size:56px;line-height:1;letter-spacing:3px;padding:24px 40px;border-radius:999px">OVROLAB.CO</p>'
                 f'<p style="margin:0;font-size:26px;font-weight:700;letter-spacing:6px;color:#CFE9E0">COMMENT “PLAN” FOR THE LINK</p>')
        extra, ring = "", RING
    else:
        tag = (f'<p style="margin:0;align-self:flex-start;background:{M};color:{INK};font-size:24px;font-weight:700;'
               f'letter-spacing:6px;padding:10px 18px;border-radius:6px">{e(kick)}</p>') if kick else ""
        cv = opts.get("visual")
        inner = (f'{tag}<h1 style="{H};color:{M};font-size:80px;line-height:1.06">{e(head)}</h1>'
                 f'<p style="margin:0;font-size:42px;line-height:1.32;max-width:888px">{e(body)}</p>'
                 )
        extra, ring = "", ("" if cv else RING)
        if cv:
            extra = f'<div style="position:absolute;left:96px;bottom:96px;width:888px">{VIS[cv["type"]](cv)}</div>'
    fonts = "".join(
        f"@font-face{{font-family:{fam};font-weight:{w};src:url({(FONTS / f).as_uri()})}}"
        for fam, w, f in [("Oxanium", 600, "oxanium-latin-600-normal.woff2"), ("Oxanium", 700, "oxanium-latin-700-normal.woff2"),
                          ("Inter", 400, "inter-latin-400-normal.woff2"), ("Inter", 600, "inter-latin-600-normal.woff2"),
                          ("Inter", 700, "inter-latin-700-normal.woff2")])
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>body{{margin:0}}{fonts}</style></head><body>"
            f'<div style="width:1080px;height:1350px;box-sizing:border-box;position:relative;overflow:hidden;background:{INK};'
            f'font-family:Inter,sans-serif;color:#fff">{ring}'
            f'<div style="position:relative;padding:96px 96px 0;display:flex;flex-direction:column;gap:32px">{BRAND}{inner}</div>'
            f'{extra}</div></body></html>')


def main(path):
    content = json.loads(Path(path).read_text())
    out = Path(path).resolve().parent / "slides"
    out.mkdir(exist_ok=True)
    chrome = next((p for p in ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"] if os.path.exists(p)), None)
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": chrome} if chrome else {}))
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for post in content["posts"]:
            assert 8 <= len(post["slides"]) <= 10, f'day {post["day"]}: need 8-10 slides'
            assert len(post["hashtags"]) <= 5, f'day {post["day"]}: max 5 hashtags'
            for i, sl in enumerate(post["slides"], 1):
                kind, head, body = sl[:3]; opts = sl[3] if len(sl) > 3 else {}
                tmp = out / "_tmp.html"
                tmp.write_text(slide_html(kind, head, body, post.get("visual") if kind == "hook" else None, opts))
                pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready")
                # overflow guard: text column must end above the cover visual / frame
                bottom = pg.evaluate("document.querySelector('body>div>div[style*=\"padding\"]').getBoundingClientRect().bottom")
                limit = 920 if (kind == "hook" or opts.get("visual")) else 1250
                if bottom > limit:
                    print(f'WARNING day {post["day"]} slide {i}: text ends at {bottom:.0f}px (limit {limit}) — shorten it')
                pg.screenshot(path=str(out / f'D{post["day"]}-{i}.png'), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
                tmp.unlink()
        b.close()
    print("rendered", sum(len(p["slides"]) for p in content["posts"]), "slides to", out)


if __name__ == "__main__":
    main(sys.argv[1])
