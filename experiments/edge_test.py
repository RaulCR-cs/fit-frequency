"""edge test: does the "close to the line" warning actually show up before real song changes?

  python -m experiments.edge_test      # writes results/edge.json

runs the four drawn outfits through the lighting sweep (0.5x to 1.5x brightness plus warm and
cool casts, wall switch off and on). for every spot where the song really changes it checks if
the photo before it was already flagged, and if the new song was the b-side it named. also
counts false alarms.
"""
import json
import pathlib
from playwright.sync_api import sync_playwright

from experiments.lighting_test import FITS, GAINS, WARMS

MODES = ["off", "full"]

JS = """([mode, colours, gains, warms]) => {
  const ff = window.__ff; ff.setWall(mode);
  const img = ff.drawFit(colours ? {...ff.SAMPLE, ...colours} : ff.SAMPLE);
  const read = (g, w) => { const im = ff.relight(img, g, w), f = ff.readFit(im), song = {genre: f.genre, key: f.key, minor: f.minor};
    const s = ff.steadiness(im, song); return {gain: g, warm: w, ...song, held: s.held, of: s.of, bside: s.bside} };
  const out = {exposure: gains.map(g => read(g, 0)), tint: warms.map(w => read(1, w))};
  ff.setWall("off");
  return out;
}"""

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def same(a, b):
    return b is not None and (a["genre"], a["key"], a["minor"]) == (b["genre"], b["key"], b["minor"])


def song(r):
    return f'{r["genre"]} {NOTES[r["key"]]} {"minor" if r["minor"] else "major"}'


def flagged(r):
    return r["held"] < r["of"]


def score(rows, tints):
    """walk from the darkest photo to the brightest, then from the well lit one to each tint. a warning
    only counts if the photo before the change had it, and it's a false alarm if the next song is the same"""
    base = next(r for r in rows if r["gain"] == 1.0)
    steps = [("exposure", a, c) for a, c in zip(rows, rows[1:])] + [("tint", base, t) for t in tints]
    changes = []
    for kind, a, c in steps:
        if not same(a, c):
            at = "gain" if kind == "exposure" else "warm"
            changes.append({"kind": kind, "from": a[at], "to": c[at], "song_from": song(a), "song_to": song(c),
                            "warned": flagged(a), "bside": same(c, a["bside"])})
    return {"changes": changes, "steps": len(steps), "warnings": sum(flagged(a) for _, a, _ in steps),
            "false_alarms": sum(flagged(a) and same(a, c) for _, a, c in steps)}


def main():
    page_url = pathlib.Path("index.html").resolve().as_uri()
    out = {"modes": MODES, "gains": GAINS, "warms": WARMS, "results": []}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(page_url)
        pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
        for mode in MODES:
            print(f"\n== wall switch {mode} ==")
            for name, colours in FITS.items():
                r = pg.evaluate(JS, [mode, colours, GAINS, WARMS])
                s = score(r["exposure"], r["tint"])
                base = next(x for x in r["exposure"] if x["gain"] == 1.0)
                out["results"].append({"mode": mode, "fit": name, "base": base, **s, **r})
                ch = s["changes"]
                print(f"{name:<34} well lit: {song(base)} held {base['held']}/{base['of']}"
                      f"{' (B-side ' + song(base['bside']) + ')' if base['bside'] else ''}")
                print(f"   {len(ch)} changes, {sum(c['warned'] for c in ch)} warned, {sum(c['bside'] for c in ch)} on the B-side | "
                      f"{s['warnings']} warnings in {s['steps']} steps, {s['false_alarms']} false alarms")
                for c in ch:
                    print(f"     {c['kind']:<8} {c['from']:>5} -> {c['to']:<5} {c['song_from']:<16} -> {c['song_to']:<16}"
                          f" warned={c['warned']} bside={c['bside']}")
        b.close()
    if errs:
        raise SystemExit(f"page errors: {errs}")
    out["totals"] = {}
    for mode in MODES:
        rs = [x for x in out["results"] if x["mode"] == mode]
        ch = [c for x in rs for c in x["changes"]]
        t = {"changes": len(ch), "warned": sum(c["warned"] for c in ch), "bside": sum(c["bside"] for c in ch),
             "steps": sum(x["steps"] for x in rs), "warnings": sum(x["warnings"] for x in rs),
             "false_alarms": sum(x["false_alarms"] for x in rs)}
        out["totals"][mode] = t
        print(f"wall {mode:<4} totals: {t['changes']} changes, {t['warned']} warned, {t['bside']} on the B-side, "
              f"{t['warnings']} warnings in {t['steps']} steps, {t['false_alarms']} false alarms")
    pathlib.Path("results/edge.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("saved results/edge.json")


if __name__ == "__main__":
    main()
