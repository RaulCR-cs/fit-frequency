"""Edge test: does the app's own "close to the line" warning come before real song changes?

  python -m experiments.edge_test      # writes results/edge.json

The app reads every photo again under six small light changes (steadiness() in index.html).
If any of them gives a different song, it warns that the fit is close to the line and names
the other song as the B-side. This script checks that warning against the lighting sweep:
the four drawn outfits at every brightness from 0.5x to 1.5x in 0.05 steps, plus six warm
and cool casts, with the white wall switch off and on.

For every place the song really changes (one brightness step to the next, or the well lit
photo against a cast) it asks two things:
  warned  was the reading on either side already flagged as close to the line?
  b-side  did the new song match the B-side that flagged reading had named?
It also counts false alarms: readings flagged as close to the line where neither
neighbouring step changed the song.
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
    """Song changes in the sweep, how many were warned about, how many landed on the named B-side."""
    changes = []
    for a, c in zip(rows, rows[1:]):
        if not same(a, c):
            changes.append({"kind": "exposure", "from": a["gain"], "to": c["gain"], "song_from": song(a), "song_to": song(c),
                            "warned": flagged(a) or flagged(c),
                            "bside": same(c, a["bside"]) or same(a, c["bside"])})
    base = next(r for r in rows if r["gain"] == 1.0)
    for t in tints:
        if not same(t, base):
            changes.append({"kind": "tint", "from": 0, "to": t["warm"], "song_from": song(base), "song_to": song(t),
                            "warned": flagged(base) or flagged(t),
                            "bside": same(t, base["bside"]) or same(base, t["bside"])})
    quiet = 0
    for i, r in enumerate(rows):
        nb = rows[max(0, i - 1):i] + rows[i + 1:i + 2]
        if flagged(r) and all(same(r, n) for n in nb):
            quiet += 1
    return {"changes": changes, "flagged": sum(flagged(r) for r in rows), "readings": len(rows), "false_alarms": quiet}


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
                      f"flagged {s['flagged']}/{s['readings']} readings, {s['false_alarms']} false alarms")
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
             "flagged": sum(x["flagged"] for x in rs), "readings": sum(x["readings"] for x in rs),
             "false_alarms": sum(x["false_alarms"] for x in rs)}
        out["totals"][mode] = t
        print(f"wall {mode:<4} totals: {t['changes']} changes, {t['warned']} warned, {t['bside']} on the B-side, "
              f"flagged {t['flagged']}/{t['readings']}, {t['false_alarms']} false alarms")
    pathlib.Path("results/edge.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("saved results/edge.json")


if __name__ == "__main__":
    main()
