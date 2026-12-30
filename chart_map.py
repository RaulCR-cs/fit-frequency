"""draws assets/map.png (and a dark one) from results/map.json

  python -m experiments.map_test
  python chart_map.py

one tiny light map per random outfit, wall switch off, sorted from the one that keeps its song in
the most squares to the one that keeps it in the fewest. a filled square kept the song. gold means
the app had warned that the outfit was close to the line.
"""
import json
import pathlib

from chart_wall import THEMES, W, LEFT, RIGHT
from experiments.map_test import APP_RULE, RULES, flagged

PER_ROW = 10
CELL, GAP = 3, 0.3      # one square of a tiny map
TILE_H, ROW_GAP = 7 * CELL, 5
TOP = 92


def random_rows(data, mode="off"):
    """the random outfits, steadiest first. ties keep the order they were made in"""
    rows = [r for r in data["results"][mode] if r["fit"].startswith("random")]
    return sorted(rows, key=lambda r: -"".join(r["map"]).count("0"))


def svg(data, t):
    rows = random_rows(data)
    squares = len(data["gains"]) * len(data["warms"])
    j = data["summary"]["off"]["rules"][APP_RULE]
    tile_w = len(data["gains"]) * CELL
    step = (RIGHT - LEFT - tile_w) / (PER_ROW - 1)
    n_rows = (len(rows) + PER_ROW - 1) // PER_ROW
    bottom = TOP + n_rows * (TILE_H + ROW_GAP)
    H = bottom + 48
    font = "font-family=\"'Segoe UI', system-ui, -apple-system, sans-serif\""
    text = lambda x, y, s, size=11.5, colour="ink2", extra="": (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{t[colour]}" {extra}>{s}</text>')
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" {font}>',
           f'<rect width="{W}" height="{H}" fill="{t["surface"]}"/>',
           text(LEFT, 24, f"{len(rows)} random outfits in {squares} kinds of light", 15, "ink", 'font-weight="600"'),
           text(LEFT, 43, "Each block is one outfit. A filled square means the song stayed."),
           text(LEFT, 59, "Sorted from the steadiest outfit to the shakiest.")]
    for x, colour, label in [(LEFT, "pick", "app warned"), (LEFT + 92, "ink", "app said steady"),
                             (LEFT + 208, "grid", "song changed")]:
        out.append(f'<rect x="{x}" y="70" width="9" height="9" rx="1.5" fill="{t[colour]}"/>')
        out.append(text(x + 14, 78.5, label, 11))
    for i, r in enumerate(rows):
        x0 = LEFT + (i % PER_ROW) * step
        y0 = TOP + (i // PER_ROW) * (TILE_H + ROW_GAP)
        kept = t["pick"] if flagged(r, data["gains"], data["warms"], *RULES[APP_RULE]) else t["ink"]
        out.append(f'<g data-fit="{r["fit"]}">')
        for y, line in enumerate(r["map"]):
            for x, c in enumerate(line):
                out.append(f'<rect x="{x0 + x * CELL:.2f}" y="{y0 + y * CELL}" width="{CELL - GAP}" height="{CELL - GAP}" '
                           f'fill="{kept if c == "0" else t["grid"]}"/>')
        out.append("</g>")
    solid = len(rows) - j["shaky"]
    out.append(text(LEFT, bottom + 18, f'Shaky: over a quarter of the {data["squares_scored"]} untried lights change the song.', 11))
    out.append(text(LEFT, bottom + 34, f'The app warned {j["caught"]} of {j["shaky"]} shaky outfits and '
                                       f'{j["solid_flagged"]} of {solid} others.', 11))
    out.append("</svg>")
    return "\n".join(out)


def main():
    data = json.loads(pathlib.Path("results/map.json").read_text(encoding="utf-8"))
    img = pathlib.Path("assets"); img.mkdir(exist_ok=True)
    svgs = {mode: svg(data, t) for mode, t in THEMES.items()}
    (img / "map.svg").write_text(svgs["light"], encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for mode, s in svgs.items():
            page = b.new_page(viewport={"width": W, "height": 300}, device_scale_factor=3)
            page.set_content(f"<!doctype html><meta charset='utf-8'><style>body{{margin:0}}svg{{display:block}}</style>{s}")
            name = "map.png" if mode == "light" else "map-dark.png"
            page.locator("svg").screenshot(path=str(img / name))
            print("saved", img / name)
        b.close()


if __name__ == "__main__":
    main()
