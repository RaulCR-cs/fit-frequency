"""Draws assets/wall.png (and a dark version) from the results the wall test saves.

  python -m experiments.wall_test   # writes results/wall.json
  python chart_wall.py              # writes assets/wall.svg, assets/wall.png, assets/wall-dark.png

The chart is plain SVG built from the numbers; Playwright turns it into PNGs, 400px wide at 3x.
"""
import json
import pathlib

LABELS = {"off": "Photo as it is", "cast": "Wall colour evened out", "full": "Wall colour and brightness"}
PANELS = [
    ("exposure_changes", "Song changes, photo 0.5x to 1.5x bright", "fewer is better"),
    ("tint_kept", "Warm or cool casts that keep the song", "more is better"),
    ("rooms_kept", "Other wall colours that keep the song", "more is better"),
]

THEMES = {
    "light": dict(surface="#e0e2de", ink="#0f0f12", ink2="#55585c", grid="#c9ccc7", series="#5f7a85", pick="#a7802f"),
    "dark": dict(surface="#0f0f12", ink="#e0e2de", ink2="#9a9d9f", grid="#2a2b2f", series="#99adb6", pick="#c9a04a"),
}

W, LEFT, RIGHT = 400, 16, 384
LABEL_W = 150                       # row labels sit left of the bars
BAR, ROW = 14, 22


def bar_path(x0, x1, y, h, r=4):
    """Bar growing right from the baseline: rounded at the data end, square at the baseline."""
    r = min(r, (x1 - x0) / 2, h / 2)
    if x1 - x0 < 1:
        return ""
    return (f"M{x0},{y} H{x1 - r:.2f} A{r},{r} 0 0 1 {x1:.2f},{y + r} "
            f"V{y + h - r} A{r},{r} 0 0 1 {x1 - r:.2f},{y + h} H{x0} Z")


def svg(data, t):
    modes, n_fits = data["modes"], len({r["fit"] for r in data["results"]})
    maxes = {"exposure_changes": n_fits * (len(data["gains"]) - 1), "tint_kept": n_fits * len(data["warms"]),
             "rooms_kept": n_fits * len(data["rooms"])}
    totals = {m: {k: sum(r[k] for r in data["results"] if r["mode"] == m) for k, _, _ in PANELS} for m in modes}
    font = "font-family=\"'Segoe UI', system-ui, -apple-system, sans-serif\""
    x0, x1 = LEFT + LABEL_W, RIGHT - 34
    top = 78
    panel_h = 30 + ROW * len(modes) + 14
    H = top + panel_h * len(PANELS) + 30
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {font}>',
           f'<rect width="{W}" height="{H}" fill="{t["surface"]}"/>',
           f'<text x="{LEFT}" y="24" font-size="15" font-weight="600" fill="{t["ink"]}">Using the wall to correct the light</text>',
           f'<text x="{LEFT}" y="43" font-size="11.5" fill="{t["ink2"]}">Four drawn outfits, each read three ways. Totals across all four.</text>',
           f'<text x="{LEFT}" y="59" font-size="11.5" fill="{t["ink2"]}">The wall fix steadies the light but trips on coloured walls.</text>']
    for p, (key, title, better) in enumerate(PANELS):
        py = top + p * panel_h
        mx = maxes[key]
        out.append(f'<text x="{LEFT}" y="{py + 12}" font-size="12" font-weight="600" fill="{t["ink"]}">{title}</text>')
        out.append(f'<text x="{RIGHT}" y="{py + 12}" font-size="11" text-anchor="end" fill="{t["ink2"]}">{better}</text>')
        for i, m in enumerate(modes):
            y = py + 26 + i * ROW
            v = totals[m][key]
            xe = x0 + (x1 - x0) * v / mx
            colour = t["pick"] if m == "full" else t["series"]
            out.append(f'<text x="{LEFT}" y="{y + 11}" font-size="11.5" fill="{t["ink"]}">{LABELS[m]}</text>')
            out.append(f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="{BAR}" fill="{t["grid"]}" opacity=".45"/>')
            out.append(f'<path d="{bar_path(x0, xe, y, BAR)}" fill="{colour}"/>')
            out.append(f'<text x="{x1 + 6}" y="{y + 11}" font-size="11.5" font-weight="600" fill="{t["ink"]}">{v}/{mx}</text>')
    out.append(f'<text x="{LEFT}" y="{H - 12}" font-size="11" fill="{t["ink2"]}">Gold is the "White wall behind me" switch in the app.</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    data = json.loads(pathlib.Path("results/wall.json").read_text(encoding="utf-8"))
    img = pathlib.Path("assets"); img.mkdir(exist_ok=True)
    svgs = {mode: svg(data, t) for mode, t in THEMES.items()}
    (img / "wall.svg").write_text(svgs["light"], encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for mode, s in svgs.items():
            page = b.new_page(viewport={"width": W, "height": 300}, device_scale_factor=3)
            page.set_content(f"<!doctype html><meta charset='utf-8'><style>body{{margin:0}}svg{{display:block}}</style>{s}")
            name = "wall.png" if mode == "light" else "wall-dark.png"
            page.locator("svg").screenshot(path=str(img / name))
            print("saved", img / name)
        b.close()


if __name__ == "__main__":
    main()
