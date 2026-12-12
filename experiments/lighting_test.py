"""Lighting test: does the same outfit get the same song in different light?

  python -m experiments.lighting_test      # writes results/lighting.json

Runs the page's own analyse() and genre rule in headless Chromium on four drawn
test outfits. Each outfit is read again with every pixel scaled from 0.5x to 1.5x
(a darker or brighter photo) and with a warm or cool colour cast. Nothing about
the clothes changes, so in a perfect reader the genre and key would never move.
"""
import json
import pathlib
from playwright.sync_api import sync_playwright

FITS = {
    "Sample (olive hoodie, navy jeans)": None,
    "All black": dict(top="#1b1b1d", hood="#111113", legs="#222226", belt="#2b2b30", shoe="#e8e8e8", stripe="#ffffff"),
    "Pastel": dict(top="#cdb8e0", hood="#bba6d0", legs="#c8dcef", belt="#b6cbe0", shoe="#fbfbfb", stripe="#f2b8b8"),
    "Bright": dict(top="#e8492c", hood="#c93a22", legs="#2846c8", belt="#1f39a8", shoe="#fbfbfb", stripe="#f5d23a"),
}
GAINS = [round(0.5 + 0.05 * i, 2) for i in range(21)]
WARMS = [-0.15, -0.1, -0.05, 0.05, 0.1, 0.15]

JS = """([colours, gains, warms]) => {
  const ff = window.__ff, img = ff.drawFit(colours ? {...ff.SAMPLE, ...colours} : ff.SAMPLE);
  const r = v => Math.round(v * 1000) / 1000;
  const row = (g, w) => { const f = ff.readFit(ff.relight(img, g, w)); return {gain: g, warm: w, genre: f.genre, key: f.key, minor: f.minor, lead: f.lead, L: r(f.L), S: r(f.S), contrast: r(f.contrast)} };
  return {exposure: gains.map(g => row(g, 0)), tint: warms.map(w => row(1, w))};
}"""

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def stable_range(rows, base):
    """Widest run of gains around 1.0 where genre, key and mode all match the untouched photo."""
    same = [r["genre"] == base["genre"] and r["key"] == base["key"] and r["minor"] == base["minor"] for r in rows]
    i = j = next(k for k, r in enumerate(rows) if r["gain"] == 1.0)
    while i > 0 and same[i - 1]:
        i -= 1
    while j < len(rows) - 1 and same[j + 1]:
        j += 1
    return rows[i]["gain"], rows[j]["gain"]


def main():
    page_url = pathlib.Path("index.html").resolve().as_uri()
    out = {"gains": GAINS, "warms": WARMS, "fits": []}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(page_url)
        pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
        for name, colours in FITS.items():
            res = pg.evaluate(JS, [colours, GAINS, WARMS])
            base = next(r for r in res["exposure"] if r["gain"] == 1.0)
            lo, hi = stable_range(res["exposure"], base)
            flips = sum(1 for a, c in zip(res["exposure"], res["exposure"][1:]) if (a["genre"], a["key"], a["minor"]) != (c["genre"], c["key"], c["minor"]))
            tint_same = sum(1 for r in res["tint"] if (r["genre"], r["key"], r["minor"]) == (base["genre"], base["key"], base["minor"]))
            out["fits"].append({"name": name, "base": base, "stable": [lo, hi], "flips": flips, "tint_same": tint_same, **res})
            print(f"{name}: {base['genre']} in {NOTES[base['key']]} {'minor' if base['minor'] else 'major'} | "
                  f"same song from {lo}x to {hi}x | {flips} changes across 0.5x to 1.5x | tint keeps it {tint_same}/{len(WARMS)}")
            for r in res["exposure"]:
                print(f"   {r['gain']:>4}  {r['genre']:<5} {NOTES[r['key']]:<2} {'min' if r['minor'] else 'maj'}  L={r['L']:.3f} S={r['S']:.3f} C={r['contrast']:.3f} lead={r['lead']}")
        b.close()
    if errs:
        raise SystemExit(f"page errors: {errs}")
    pathlib.Path("results/lighting.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("saved results/lighting.json")


if __name__ == "__main__":
    main()
