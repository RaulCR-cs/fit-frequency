"""map test: how much of the light map keeps each outfit's song, and does the warning see it coming?

  python -m experiments.map_test            # writes results/map.json, takes about 20 minutes
  python -m experiments.map_test --seed 2   # a second set of outfits, writes results/map_check.json
  python -m experiments.map_test --rescore  # redoes the sums in results/map.json without a browser

builds 200 outfits from random clothing colors in the app's own color list (same wall as the
sample), adds the four drawn outfits from the lighting test, and draws every one's light map with
the wall switch off and on. the warning only looks at a few spots near the middle, so it gets
judged on the squares none of the candidate checks look at. the app's 8 spot rule was picked on
seed 1, and seed 2 is there to check it on outfits it wasn't picked on.
"""
import argparse
import json
import pathlib
import random
from statistics import median

from playwright.sync_api import sync_playwright

from experiments.lighting_test import FITS

N = 200
MODES = ["off", "full"]
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# candidate warnings, as (brightness, cast) spots on the map. a fit is flagged when the song changes
# in at least `need` of them
NEAR = [(0.95, 0), (1.05, 0), (1, 0.05), (1, -0.05)]
SIX = [(0.9, 0), (0.95, 0), (1.05, 0), (1.1, 0), (1, -0.05), (1, 0.05)]
EIGHT = SIX + [(1, -0.1), (1, 0.1)]      # same order as PROBES in the page, so a tied b-side matches
# the app used to run 6 spots with the wall switch off and 4 with it on. it now runs 8 for both
RULES = {"4 spots": (NEAR, 1), "6 spots": (SIX, 1), "8 spots": (EIGHT, 1), "8 spots, 2 changes": (EIGHT, 2)}
APP_RULE = "8 spots"
OLD_RULE = {"off": "6 spots", "full": "4 spots"}
SKIP = set(EIGHT) | {(1, 0)}  # left out of the score: every spot a check looks at, and the photo itself
SHAKY = 0.75  # an outfit is shaky when it keeps its song in less than this share of the other squares

JS = """([mode, fits]) => {
  const ff = window.__ff; ff.setWall(mode);
  const id = r => `${r.genre} ${r.key} ${r.minor ? 1 : 0}`;
  const out = fits.map(colours => {
    const img = ff.drawFit(colours ? {...ff.SAMPLE, ...colours} : ff.SAMPLE), base = ff.readFit(img);
    const st = ff.steadiness(img, base), songs = [id(base)];
    const map = ff.lightMap(img, base).map(row => row.map(r => {
      let i = songs.indexOf(id(r)); if (i < 0) i = songs.push(id(r)) - 1; return String.fromCharCode(48 + i) }).join(""));
    return {songs, map, held: st.held, of: st.of, bside: st.bside ? id(st.bside) : 0};
  });
  ff.setWall("off");
  return out;
}"""


def darker(colour, k=0.85):
    return "#" + "".join(f"{round(int(colour[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def random_fits(named, n, seed):
    """hoodie a bit darker than the top and belt a bit darker than the legs, like the drawn outfits"""
    rng = random.Random(seed)
    colours = ["#" + "".join(f"{v:02x}" for v in rgb) for _, rgb in named]
    fits = []
    for _ in range(n):
        top, legs, shoe, stripe = (rng.choice(colours) for _ in range(4))
        fits.append(dict(top=top, hood=darker(top), legs=legs, belt=darker(legs), shoe=shoe, stripe=stripe))
    return fits


def cells(row, gains, warms):
    """the map as {(gain, cast): song number}, 0 being the photo's own song"""
    return {(g, w): ord(c) - 48 for w, line in zip(warms, row["map"]) for g, c in zip(gains, line)}


def hold(row, gains, warms, skip=SKIP):
    m = cells(row, gains, warms)
    rest = [v for k, v in m.items() if k not in skip]
    return sum(v == 0 for v in rest) / len(rest)


def flagged(row, gains, warms, spots, need):
    m = cells(row, gains, warms)
    return sum(m[s] != 0 for s in spots) >= need


def judge(rows, gains, warms, spots, need):
    flags = [flagged(r, gains, warms, spots, need) for r in rows]
    holds = [hold(r, gains, warms) for r in rows]
    shaky = [h < SHAKY for h in holds]
    yes = [h for f, h in zip(flags, holds) if f]
    no = [h for f, h in zip(flags, holds) if not f]
    return {"flagged": sum(flags), "shaky": sum(shaky), "caught": sum(f and s for f, s in zip(flags, shaky)),
            "solid_flagged": sum(f and not s for f, s in zip(flags, shaky)),
            "median_hold_flagged": round(median(yes), 3) if yes else None,
            "median_hold_steady": round(median(no), 3) if no else None}


def named_bside(row, gains, warms, spots):
    """the song number the app would call the b-side: the one most of its spots changed to (first one wins a tie)"""
    m = cells(row, gains, warms)
    seen = {}
    for s in spots:
        if m[s]:
            seen[m[s]] = seen.get(m[s], 0) + 1
    return max(seen, key=seen.get) if seen else None


def bside_check(rows, gains, warms, spots):
    """is the named b-side the most common other song in the squares the warning didn't look at? ties count"""
    hit = tried = 0
    for r in rows:
        named = named_bside(r, gains, warms, spots)
        if named is None:
            continue
        m = cells(r, gains, warms)
        counts = {}
        for k, v in m.items():
            if k not in SKIP and v:
                counts[v] = counts.get(v, 0) + 1
        if not counts:
            continue
        tried += 1
        hit += counts.get(named, 0) == max(counts.values())
    return hit, tried


def run_maps(seed):
    page_url = pathlib.Path("index.html").resolve().as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(page_url)
        pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
        gains, warms, probes = pg.evaluate("[window.__ff.MAP_GAINS, window.__ff.MAP_WARMS, window.__ff.PROBES]")
        assert [tuple(x) for x in probes] != [] and {tuple(x) for x in probes} == set(RULES[APP_RULE][0]), \
            f"the page checks {probes}, which isn't the {APP_RULE} rule"
        rand = random_fits(pg.evaluate("window.__ff.NAMED"), N, seed)
        names = list(FITS) + [f"random {i + 1}" for i in range(N)]
        colours = list(FITS.values()) + rand
        results = {}
        for mode in MODES:
            rows = []
            for i in range(0, len(colours), 12):
                rows += pg.evaluate(JS, [mode, colours[i:i + 12]])
                print(f"wall {mode}: {len(rows)}/{len(colours)}", flush=True)
            # the page's own warning and the same spots read off the map have to agree
            bad = [n for n, r in zip(names, rows)
                   if (r.pop("held") < r.pop("of")) != flagged(r, gains, warms, *RULES[APP_RULE])]
            assert not bad, f"wall {mode}: map and warning disagree on {bad}"
            # named_bside gives the song's number in r["songs"], the page gives the song itself
            bad = [n for n, r in zip(names, rows)
                   if r.pop("bside") != (r["songs"][named_bside(r, gains, warms, EIGHT) or 0]
                                         if named_bside(r, gains, warms, EIGHT) else 0)]
            assert not bad, f"wall {mode}: map and page name a different b-side for {bad}"
            results[mode] = [{"fit": n, "colours": c, **r} for n, c, r in zip(names, colours, rows)]
        b.close()
    if errs:
        raise SystemExit(f"page errors: {errs}")
    return {"seed": seed, "random_fits": N, "gains": gains, "warms": warms, "shaky_below": SHAKY,
            "squares_scored": len(gains) * len(warms) - len(SKIP), "summary": {}, "results": results}


def score(out):
    gains, warms = out["gains"], out["warms"]
    for mode in MODES:
        rand_rows = [r for r in out["results"][mode] if r["fit"].startswith("random")]
        whole = [hold(r, gains, warms, {(1, 0)}) for r in rand_rows]
        s = {"outfits": len(rand_rows), "median_hold": round(median(whole), 3),
             "hold_everywhere": sum(h == 1 for h in whole), "hold_under_half": sum(h < 0.5 for h in whole)}
        s["bside_most_common"], s["bside_named"] = bside_check(rand_rows, gains, warms, RULES[APP_RULE][0])
        # what changes when the song does: share of all changed squares where each part is different
        parts, changed = [0, 0, 0], 0
        for r in rand_rows:
            base = r["songs"][0].split()
            for v in cells(r, gains, warms).values():
                if v:
                    changed += 1
                    parts = [n + (a != b) for n, a, b in zip(parts, r["songs"][v].split(), base)]
        s["changed_squares"] = changed
        s["changed_genre"], s["changed_key"], s["changed_mode"] = parts
        s["rules"] = {name: judge(rand_rows, gains, warms, *rule) for name, rule in RULES.items()}
        out["summary"][mode] = s
        print(f"\n== wall switch {mode}, {len(rand_rows)} random outfits ==")
        print(f"median share of the map that keeps the song {s['median_hold']:.0%}, {s['hold_everywhere']} keep it everywhere, "
              f"{s['hold_under_half']} lose it in more than half")
        print(f"{changed} changed squares: genre differs in {parts[0]}, key in {parts[1]}, major/minor in {parts[2]}")
        print(f"b-side was the most common other song for {s['bside_most_common']} of {s['bside_named']}")
        for name, j in s["rules"].items():
            tag = " (app)" if name == APP_RULE else " (app before)" if name == OLD_RULE[mode] else ""
            print(f"  {name + tag:<30} flags {j['flagged']:>3}, catches {j['caught']}/{j['shaky']} shaky, "
                  f"flags {j['solid_flagged']}/{len(rand_rows) - j['shaky']} solid ones, "
                  f"median hold flagged {j['median_hold_flagged']} vs steady {j['median_hold_steady']}")


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--seed", type=int, default=1)
    args.add_argument("--rescore", action="store_true")
    args = args.parse_args()
    path = pathlib.Path("results/map.json" if args.seed == 1 else "results/map_check.json")
    out = json.loads(path.read_text(encoding="utf-8")) if args.rescore else run_maps(args.seed)
    for rows in out["results"].values():
        for r in rows:
            for k in ("held", "of", "bside"):
                r.pop(k, None)
    score(out)
    text = json.dumps(out, separators=(",", ":")).replace('{"fit"', '\n{"fit"')
    path.write_text(text + "\n", encoding="utf-8")
    print(f"saved {path.as_posix()}")


if __name__ == "__main__":
    main()
