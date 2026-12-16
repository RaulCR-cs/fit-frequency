"""wall test: can the wall behind the outfit undo bad light, and what does it cost?

  python -m experiments.wall_test      # writes results/wall.json

same four outfits as lighting_test.py, read three ways: off (photo as is), cast (even out the
wall's colour) and full (also make the wall as bright as a pale wall). each gets scored on
brightness changes, warm and cool casts, and other wall colours. that last one is the cost,
a beige wall looks just like a white one under a warm lamp.
"""
import json
import pathlib
from playwright.sync_api import sync_playwright

from experiments.lighting_test import FITS, GAINS, WARMS

MODES = ["off", "cast", "full"]
ROOMS = {
    "White": ("#f3f2ef", "#e2e0dc"),
    "Pale blue": ("#cfdbe6", "#bccad6"),
    "Beige": ("#dcc9a8", "#c9b593"),
    "Sage": ("#b9c4ae", "#a6b29b"),
    "Charcoal": ("#3a3a3e", "#2c2c30"),
}

JS = """([mode, colours, gains, warms, rooms]) => {
  const ff = window.__ff; ff.setWall(mode);
  const fit = colours ? {...ff.SAMPLE, ...colours} : ff.SAMPLE, img = ff.drawFit(fit);
  const song = f => ({genre: f.genre, key: f.key, minor: f.minor, lead: f.lead});
  const out = {
    exposure: gains.map(g => ({gain: g, ...song(ff.readFit(ff.relight(img, g, 0)))})),
    tint: warms.map(w => ({warm: w, ...song(ff.readFit(ff.relight(img, 1, w)))})),
    rooms: Object.entries(rooms).map(([name, [bg, floor]]) => ({room: name, ...song(ff.readFit(ff.drawFit({...fit, bg, floor})))})),
  };
  ff.setWall("off");
  return out;
}"""


def same(a, b):
    return (a["genre"], a["key"], a["minor"]) == (b["genre"], b["key"], b["minor"])


def main():
    page_url = pathlib.Path("index.html").resolve().as_uri()
    out = {"modes": MODES, "rooms": list(ROOMS), "gains": GAINS, "warms": WARMS, "results": []}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(page_url)
        pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
        for mode in MODES:
            print(f"\n== {mode} ==")
            for name, colours in FITS.items():
                r = pg.evaluate(JS, [mode, colours, GAINS, WARMS, ROOMS])
                base = next(x for x in r["exposure"] if x["gain"] == 1.0)
                score = {
                    "exposure_changes": sum(not same(a, c) for a, c in zip(r["exposure"], r["exposure"][1:])),
                    "tint_kept": sum(same(x, base) for x in r["tint"]),
                    "rooms_kept": sum(same(x, base) for x in r["rooms"]),
                }
                out["results"].append({"mode": mode, "fit": name, "base": base, **score, **r})
                moved = [f'{x["room"]} {x["genre"]} {x["key"]}{"m" if x["minor"] else ""}' for x in r["rooms"] if not same(x, base)]
                print(f"{name:<34} {base['genre']:<5} exposure changes {score['exposure_changes']:>2} | tint {score['tint_kept']}/6 | "
                      f"rooms {score['rooms_kept']}/5{'  (moved: ' + ', '.join(moved) + ')' if moved else ''}")
        b.close()
    if errs:
        raise SystemExit(f"page errors: {errs}")
    for mode in MODES:
        rs = [x for x in out["results"] if x["mode"] == mode]
        print(f"{mode:<5} totals: exposure changes {sum(x['exposure_changes'] for x in rs)}, "
              f"tint kept {sum(x['tint_kept'] for x in rs)}/24, rooms kept {sum(x['rooms_kept'] for x in rs)}/20")
    pathlib.Path("results/wall.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("saved results/wall.json")


if __name__ == "__main__":
    main()
