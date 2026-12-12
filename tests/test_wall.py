# Checks the "White wall behind me" switch. Usage: python tests/test_wall.py index.html
# With it on, a pastel outfit photographed at 0.6x brightness or under a warm lamp must get
# the same song as the well lit photo. With it off, the app must read the photo as before.
import sys, pathlib
from playwright.sync_api import sync_playwright

PASTEL = dict(top="#cdb8e0", hood="#bba6d0", legs="#c8dcef", belt="#b6cbe0", shoe="#fbfbfb", stripe="#f2b8b8")
JS = """([mode, fit]) => { const ff = __ff; ff.setWall(mode); const img = ff.drawFit({...ff.SAMPLE, ...fit});
  const s = f => `${f.genre} ${f.key} ${f.minor ? "minor" : "major"}`;
  const r = {lit: s(ff.readFit(img)), dim: s(ff.readFit(ff.relight(img, .6, 0))), warm: s(ff.readFit(ff.relight(img, 1, .15)))};
  ff.setWall("off"); return r }"""

page = pathlib.Path(sys.argv[1]).resolve().as_uri()
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
    on, off = pg.evaluate(JS, ["full", PASTEL]), pg.evaluate(JS, ["off", PASTEL])
    print("switch on: ", on); print("switch off:", off)
    if not on["lit"] == on["dim"] == on["warm"]: fails.append("switch on: dim or warm photo changed the song")
    if off["lit"] == off["dim"]: fails.append("switch off: expected the old reading, where the dim photo changes the song")
    if off["lit"] != "lofi 9 major": fails.append(f"switch off: the well lit pastel should stay lo-fi in A major, got {off['lit']}")
    b.close()
fails += errs
print("fails:", fails)
sys.exit(1 if fails else 0)
