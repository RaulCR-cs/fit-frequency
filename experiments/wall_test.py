"""Wall test: can the wall behind the outfit undo bad light, and what does that cost?

  python -m experiments.wall_test      # writes results/wall.json

Reads the same four drawn outfits as lighting_test.py three ways:
  off   the photo as it is (what the app did before)
  cast  scale each colour channel until the wall is grey, keeping its brightness
  full  the same, then also scale until the wall is as bright as a pale wall (228 of 255)

Each way gets three scores per outfit:
  exposure  song changes as every pixel goes from 0.5x to 1.5x (lower is better)
  tint      warm or cool casts that keep the song, of 6 (higher is better)
  rooms     walls of other colours that keep the song, of 5 (higher is better)
The room score is the price of using the wall: a real beige wall looks just like
a white wall under a warm lamp, so evening one out also shifts the other.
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
