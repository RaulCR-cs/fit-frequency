# checks the "close to the line" warning and the b-side button. usage: python tests/test_edge.py index.html
# the sample outfit keeps its song under every small light change, so no b-side.
# the bright outfit's lightness sits right on the major/minor line, so it has to get a b-side,
# and "Play the B-side" has to switch the song to it and back.
import sys, pathlib
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from experiments.edge_test import score


def photo(key, held, bside=None, gain=1.0, warm=0):
    side = None if bside is None else dict(genre="house", key=bside, minor=False)
    return dict(genre="house", key=key, minor=False, held=held, of=6, bside=side, gain=gain, warm=warm)


# a warning on the photo after the change is too late, so it can't count
late = score([photo(0, 6, gain=0.95), photo(5, 3, 0)], [])
assert (late["changes"][0]["warned"], late["changes"][0]["bside"]) == (False, False), late
early = score([photo(0, 3, 5, gain=0.95), photo(5, 6)], [])
assert (early["changes"][0]["warned"], early["changes"][0]["bside"], early["false_alarms"]) == (True, True, 0), early
quiet = score([photo(0, 3, 5, gain=0.95), photo(0, 6)], [])
assert (quiet["changes"], quiet["warnings"], quiet["false_alarms"]) == ([], 1, 1), quiet

BRIGHT = dict(top="#e8492c", hood="#c93a22", legs="#2846c8", belt="#1f39a8", shoe="#fbfbfb", stripe="#f5d23a")
LOAD = """fit => new Promise(r => { const ff = __ff, c = ff.drawFit({...ff.SAMPLE, ...fit}), im = new Image();
  im.onload = () => { load(im, false); r() }; im.src = c.toDataURL() })"""
# every line the card draws, so the test can see what gets saved
CARD = """() => { const proto = CanvasRenderingContext2D.prototype, real = proto.fillText, out = [];
  proto.fillText = function (t, ...a) { out.push(t); return real.call(this, t, ...a) };
  try { card() } finally { proto.fillText = real } return out.filter(t => /^[AB]-SIDE/.test(t)) }"""
READ = "[mGenre.textContent, mKey.textContent, edge.textContent, bside.hidden, bside.textContent]"

page = pathlib.Path(sys.argv[1]).resolve().as_uri()
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
    sample = pg.evaluate(READ); print("sample:", sample)
    # a 10% cooler photo of the sample comes out in D# minor, so it sits close to a line
    if "held under 7 of 8" not in sample[2] or "R&B in D# minor" not in sample[2] or sample[3]:
        fails.append("sample: expected 7 of 8 with a B-side in D# minor")
    pg.evaluate(LOAD, BRIGHT)
    a = pg.evaluate(READ); print("bright A-side:", a)
    if a[:2] != ["House", "C major"]: fails.append(f"bright: expected House in C major, got {a[:2]}")
    if a[3] or "B-side is House in C minor" not in a[2]: fails.append("bright: expected a B-side of House in C minor")
    pg.click("#bside"); bs = pg.evaluate(READ); print("bright B-side:", bs)
    if bs[:2] != ["House", "C minor"] or bs[4] != "Back to the A-side": fails.append("B-side button did not switch to C minor")
    pg.click("#bside"); back = pg.evaluate(READ); print("back:", back)
    if back[:2] != a[:2]: fails.append("pressing it again did not return to the A-side")
    # the check reads the photo's own genre, so a picked genre has to say so
    pg.click('[data-g="rnb"]'); picked = pg.evaluate(READ); print("picked:", picked)
    if not picked[2].startswith("You picked the genre. This check is about the photo's own read, House in C major."):
        fails.append("picked genre: the message should say it is about the photo's own read")
    # the b-side belongs to the photo's own song, so a card with a picked genre leaves it off
    if pg.evaluate(CARD): fails.append(f"picked genre: the card still prints {pg.evaluate(CARD)}")
    pg.click('[data-g="house"]')
    if pg.evaluate(CARD) != ["B-SIDE  ·  HOUSE IN C MINOR"]: fails.append(f"auto genre: the card prints {pg.evaluate(CARD)}")
    if pg.evaluate(READ)[2] != a[2]: fails.append("back on the auto genre the message should be as before")
    # same again from the b-side
    pg.click("#bside")
    if pg.evaluate(CARD) != ["A-SIDE  ·  HOUSE IN C MAJOR"]: fails.append(f"b-side: the card prints {pg.evaluate(CARD)}")
    pg.click('[data-g="rnb"]'); mixed = pg.evaluate(READ); print("picked on the B-side:", mixed)
    if pg.evaluate(CARD): fails.append(f"picked on the b-side: the card still prints {pg.evaluate(CARD)}")
    if "Playing the B-side" in mixed[2]: fails.append("picked on the b-side: it isn't playing the B-side any more")
    pg.click("#bside")
    # the wall switch changes how the photo is read, and the check tries the same 8 changes either way
    pg.click("#wall"); pg.evaluate(LOAD, {}); on = pg.evaluate(READ); print("wall on:", on)
    if "all 8 small changes" not in on[2]: fails.append("wall on: expected a steady song over 8 checks")
    pg.click("#wall"); pg.evaluate(LOAD, {}); off = pg.evaluate(READ); print("wall off:", off)
    if off[2] != sample[2]: fails.append("wall off again: expected the same message as the first read")
    b.close()
fails += errs
print("fails:", fails)
sys.exit(1 if fails else 0)
