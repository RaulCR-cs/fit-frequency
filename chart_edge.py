"""Draws assets/edge.png (and a dark version) from the results the edge test saves.

  python -m experiments.edge_test   # writes results/edge.json
  python chart_edge.py              # writes assets/edge.svg, assets/edge.png, assets/edge-dark.png

One row per outfit, one square per brightness from 0.5x to 1.5x. A gold square is a reading the
app flagged as close to the line. A tick between two squares is a place where the song really
changed. Same plain SVG to PNG route as chart_wall.py.
"""
import json
import pathlib

from chart_wall import THEMES, W, LEFT, RIGHT

SHORT = {"Sample (olive hoodie, navy jeans)": "Olive sample", "All black": "All black", "Pastel": "Pastel", "Bright": "Bright"}
PANELS = [("off", "White wall switch off"), ("full", "White wall switch on")]
LABEL_W, CELL_GAP, SQ, ROW = 84, 2, 11, 20


def same(a, b):
    return (a["genre"], a["key"], a["minor"]) == (b["genre"], b["key"], b["minor"])


def svg(data, t):
    gains = data["gains"]
    x0 = LEFT + LABEL_W
    step = (RIGHT - x0) / len(gains)
    font = "font-family=\"'Segoe UI', system-ui, -apple-system, sans-serif\""
    top = 92
    fits = list(dict.fromkeys(r["fit"] for r in data["results"]))
    panel_h = 24 + ROW * len(fits) + 30
    H = top + panel_h * len(PANELS) + 40
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {font}>',
           f'<rect width="{W}" height="{H}" fill="{t["surface"]}"/>',
           f'<text x="{LEFT}" y="24" font-size="15" font-weight="600" fill="{t["ink"]}">Does the warning come before the song changes?</text>',
           f'<text x="{LEFT}" y="43" font-size="11.5" fill="{t["ink2"]}">Each square is one photo brightness. Gold means the app said</text>',
           f'<text x="{LEFT}" y="59" font-size="11.5" fill="{t["ink2"]}">"close to the line". A tick marks a real song change.</text>']
    tot = data["totals"]
    for p, (mode, title) in enumerate(PANELS):
        py = top + p * panel_h
        ch = [c for x in data["results"] if x["mode"] == mode for c in x["changes"] if c["kind"] == "exposure"]
        out.append(f'<text x="{LEFT}" y="{py + 10}" font-size="12" font-weight="600" fill="{t["ink"]}">{title}</text>')
        out.append(f'<text x="{RIGHT}" y="{py + 10}" font-size="11" text-anchor="end" fill="{t["ink2"]}">'
                   f'{sum(c["warned"] for c in ch)} of {len(ch)} changes warned</text>')
        for i, fit in enumerate(fits):
            r = next(x for x in data["results"] if x["mode"] == mode and x["fit"] == fit)
            rows = r["exposure"]
            y = py + 22 + i * ROW
            out.append(f'<text x="{LEFT}" y="{y + 9.5}" font-size="11.5" fill="{t["ink"]}">{SHORT.get(fit, fit)}</text>')
            for j, row in enumerate(rows):
                x = x0 + j * step + CELL_GAP / 2
                flag = row["held"] < row["of"]
                fill = t["pick"] if flag else t["grid"]
                out.append(f'<rect x="{x:.2f}" y="{y}" width="{step - CELL_GAP:.2f}" height="{SQ}" rx="2" fill="{fill}"/>')
                if j and not same(rows[j - 1], row):
                    xt = x0 + j * step
                    out.append(f'<rect x="{xt - 1:.2f}" y="{y - 3}" width="2" height="{SQ + 6}" fill="{t["ink"]}"/>')
        ay = py + 22 + len(fits) * ROW + 4
        for g in (0.5, 1.0, 1.5):
            j = gains.index(g)
            xc = x0 + j * step + step / 2
            out.append(f'<text x="{xc:.2f}" y="{ay + 8}" font-size="10.5" text-anchor="middle" fill="{t["ink2"]}">{g:g}x</text>')
    off = tot["off"]
    out.append(f'<text x="{LEFT}" y="{H - 26}" font-size="11" fill="{t["ink2"]}">Switch off, warm and cool casts included: {off["warned"]} of {off["changes"]} changes</text>')
    out.append(f'<text x="{LEFT}" y="{H - 11}" font-size="11" fill="{t["ink2"]}">were warned, and {off["bside"]} landed on the B-side the app had named.</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    data = json.loads(pathlib.Path("results/edge.json").read_text(encoding="utf-8"))
    img = pathlib.Path("assets"); img.mkdir(exist_ok=True)
    svgs = {mode: svg(data, t) for mode, t in THEMES.items()}
    (img / "edge.svg").write_text(svgs["light"], encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for mode, s in svgs.items():
            page = b.new_page(viewport={"width": W, "height": 300}, device_scale_factor=3)
            page.set_content(f"<!doctype html><meta charset='utf-8'><style>body{{margin:0}}svg{{display:block}}</style>{s}")
            name = "edge.png" if mode == "light" else "edge-dark.png"
            page.locator("svg").screenshot(path=str(img / name))
            print("saved", img / name)
        b.close()


if __name__ == "__main__":
    main()
