# checks the light map. usage: python tests/test_map.py index.html
# the sample outfit changes key under strong cool light, so its map has sides the small checks never found.
import sys, pathlib
from playwright.sync_api import sync_playwright

BRIGHT = dict(top="#e8492c", hood="#c93a22", legs="#2846c8", belt="#1f39a8", shoe="#fbfbfb", stripe="#f5d23a")
LOAD = """fit => new Promise(r => { const ff = __ff, c = ff.drawFit({...ff.SAMPLE, ...fit}), im = new Image();
  im.onload = () => { load(im, false); r() }; im.src = c.toDataURL() })"""
CARD = """() => { const proto = CanvasRenderingContext2D.prototype, real = proto.fillText, out = [];
  proto.fillText = function (t, ...a) { out.push(t); return real.call(this, t, ...a) };
  try { card() } finally { proto.fillText = real } return out.filter(t => /^[A-Z]-SIDE/.test(t)) }"""
MAP = """() => ({squares: mapGrid.children.length, a: mapGrid.querySelectorAll('.s0').length,
  photo: mapGrid.querySelector('.photo').getAttribute('aria-label'), note: mapNote.textContent,
  sides: [...mapSides.children].map(b => [b.querySelector('i').textContent, b.querySelector('small').textContent,
    b.getAttribute('aria-pressed')])})"""
READ = "[mKey.textContent, edge.textContent, bside.hidden, bside.textContent]"
BUILT = "() => !lmap.hidden && mapGrid.children.length === 77"

page = pathlib.Path(sys.argv[1]).resolve().as_uri()
fails = []


def check(ok, what):
    if not ok:
        fails.append(what)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)

    check(pg.evaluate("lmap.hidden"), "the map should start closed")
    pg.click("#mapBtn"); pg.wait_for_function(BUILT, timeout=90000)
    m = pg.evaluate(MAP); print("sample map:", m)
    total = sum(int(s[1].split()[0]) for s in m["sides"])
    check(total == 77, f"sample: the sides add up to {total}, not 77")
    check(m["sides"][0][:2] == ["A", f"{m['a']} of 77"], "sample: side A should count the A squares")
    check(m["note"] == f"Your song holds in {m['a']} of 77 squares.", f"sample: note says {m['note']}")
    check(m["photo"].startswith("your photo: A-side"), f"sample: the middle square is {m['photo']}")
    r = pg.evaluate(READ)
    check(not r[2] and r[3] == "Play the B-side" and "R&B in D# minor" in r[1], f"sample: the check should name its B-side, got {r}")

    # a square from another light: the song, the message, the button and the card all follow
    check(len(m["sides"]) >= 3, "sample: expected a C-side to pick")
    own = pg.evaluate(READ)[0]
    pg.locator("#mapGrid .s2").first.click(); pg.wait_for_timeout(200)
    r = pg.evaluate(READ); print("picked C:", r)
    check(r[0] != own, "C-side: the key should have changed")
    check(r[1].startswith("Playing the C-side. The photo itself reads as"), f"C-side: message says {r[1]}")
    check(not r[2] and r[3] == "Back to the A-side", "C-side: there should be a way back")
    card = pg.evaluate(CARD); print("card:", card)
    check(len(card) == 1 and card[0].startswith("A-SIDE"), f"C-side: the card prints {card}")
    check([s[2] for s in pg.evaluate(MAP)["sides"]][:3] == ["false", "false", "true"], "C-side: the legend should show C")
    check(pg.inner_text("#play") == "Stop", "tapping a square should start the beat")

    pg.click('[data-g="house"]')
    r = pg.evaluate(READ)
    check(r[1].startswith("You picked the genre, and the key comes from the C-side."), f"genre on C: {r[1]}")
    check(pg.evaluate(CARD) == [], "genre on C: no side line on the card")
    pg.click("#bside")
    check(pg.evaluate(READ)[0] == own and pg.evaluate(CARD) == ["B-SIDE  ·  R&B IN D# MINOR"],
          f"back to A: own key and the sample's B-side on the card, got {pg.evaluate(CARD)}")

    # arrow keys move around the grid and enter plays the square
    pg.focus("#mapGrid .photo"); pg.keyboard.press("ArrowDown"); pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter")
    at = pg.evaluate("[document.activeElement.dataset.y, document.activeElement.dataset.x, mapGrid.querySelectorAll('[tabindex=\"0\"]').length]")
    check(at == ["5", "5", 1], f"keyboard: ended on {at}")

    # a new photo rebuilds the open map, and the bright outfit's B-side is the one the check named
    pg.evaluate(LOAD, BRIGHT); pg.wait_for_function(BUILT, timeout=90000)
    pg.locator("#mapSides .side").nth(1).click()
    r = pg.evaluate(READ); print("bright B:", r)
    check(r[0] == "C minor" and r[1].startswith("Playing the B-side"), f"bright: B should be C minor, got {r}")

    # the wall switch rebuilds it too and goes back to the A-side
    pg.click("#wall"); pg.wait_for_function(BUILT, timeout=90000)
    r = pg.evaluate(READ); print("wall on:", r)
    check("Playing" not in r[1], "wall on: should be back on the A-side")
    pg.click("#wall"); pg.wait_for_function(BUILT, timeout=90000)

    # closing it while it's still reading leaves it closed
    pg.evaluate(LOAD, {}); pg.click("#mapBtn"); pg.wait_for_timeout(3000)
    check(pg.evaluate("lmap.hidden && mapBtn.textContent === 'Show the light map'"), "closed mid-read: it came back")
    pg.click("#mapBtn"); pg.wait_for_function(BUILT, timeout=90000)
    b.close()
fails += errs
print("fails:", fails)
sys.exit(1 if fails else 0)
