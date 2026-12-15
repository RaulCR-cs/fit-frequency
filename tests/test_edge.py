# Checks the "close to the line" warning and the B-side button. Usage: python tests/test_edge.py index.html
# The sample outfit holds its song under every small light change, so it gets no B-side.
# The bright outfit's lightness sits on the major and minor line, so it must get a B-side,
# and pressing "Play the B-side" must switch the song to it and back.
import sys, pathlib
from playwright.sync_api import sync_playwright

BRIGHT = dict(top="#e8492c", hood="#c93a22", legs="#2846c8", belt="#1f39a8", shoe="#fbfbfb", stripe="#f5d23a")
LOAD = """fit => new Promise(r => { const ff = __ff, c = ff.drawFit({...ff.SAMPLE, ...fit}), im = new Image();
  im.onload = () => { load(im, false); r() }; im.src = c.toDataURL() })"""
READ = "[mGenre.textContent, mKey.textContent, edge.textContent, bside.hidden, bside.textContent]"

page = pathlib.Path(sys.argv[1]).resolve().as_uri()
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
    sample = pg.evaluate(READ); print("sample:", sample)
    if not sample[2].startswith("Steady") or not sample[3]: fails.append("sample: expected a steady song and no B-side button")
    pg.evaluate(LOAD, BRIGHT)
    a = pg.evaluate(READ); print("bright A-side:", a)
    if a[:2] != ["House", "C major"]: fails.append(f"bright: expected House in C major, got {a[:2]}")
    if a[3] or "B-side is House in C minor" not in a[2]: fails.append("bright: expected a B-side of House in C minor")
    pg.click("#bside"); bs = pg.evaluate(READ); print("bright B-side:", bs)
    if bs[:2] != ["House", "C minor"] or bs[4] != "Back to the A-side": fails.append("B-side button did not switch to C minor")
    pg.click("#bside"); back = pg.evaluate(READ); print("back:", back)
    if back[:2] != a[:2]: fails.append("pressing it again did not return to the A-side")
    b.close()
fails += errs
print("fails:", fails)
sys.exit(1 if fails else 0)
