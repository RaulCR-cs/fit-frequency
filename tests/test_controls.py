# a genre picked by hand has to survive a redraw, and a failed recording has to
# give the buttons back. usage: python tests/test_controls.py index.html
import sys, pathlib
from playwright.sync_api import sync_playwright

PRESSED = "document.querySelector('#genres [aria-pressed=true]').dataset.g"
AUTO = "[...document.querySelectorAll('#genres .chip')].find(c => c.textContent.endsWith('(auto)')).dataset.g"
BREAK = """how => { const real = MediaRecorder.prototype.start, cap = HTMLCanvasElement.prototype.captureStream;
  window.__tracks = [];
  HTMLCanvasElement.prototype.captureStream = function (n) { const s = cap.call(this, n); window.__tracks.push(...s.getVideoTracks()); return s };
  MediaRecorder.prototype.start = function (n) { MediaRecorder.prototype.start = real;
    if (how === "throws") throw new Error("no recorder");
    real.call(this, n); setTimeout(() => this.dispatchEvent(new Event("error")), 500) } }"""

page = pathlib.Path(sys.argv[1]).resolve().as_uri()
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_page(accept_downloads=True); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)

    pg.click("[data-g=house]")
    for n in (1, 2):
        pg.click("#wall")
        if pg.evaluate(PRESSED) != "house": fails.append(f"wall click {n} dropped the picked genre")
    pg.click(f"[data-g={pg.evaluate(AUTO)}]")
    for n in (1, 2):
        pg.click("#wall")
        if pg.evaluate(PRESSED) != pg.evaluate(AUTO): fails.append(f"auto mode, wall click {n}: genre is not the auto one")

    for how in ("throws", "errors"):
        pg.evaluate(BREAK, how); pg.click("#clip"); pg.wait_for_timeout(2000)
        if pg.evaluate("document.getElementById('play').disabled"): fails.append(f"recorder {how}: play stays disabled")
        if pg.inner_text("#clip") != "Save 15s clip": fails.append(f"recorder {how}: clip button reads {pg.inner_text('#clip')!r}")
        if pg.inner_text("#play") != "Play the beat": fails.append(f"recorder {how}: beat still playing")
        if pg.evaluate("__tracks.some(t => t.readyState !== 'ended')"): fails.append(f"recorder {how}: video track still live")

    if not fails:
        pg.click("#play"); pg.wait_for_timeout(300)
        if pg.inner_text("#play") != "Stop": fails.append("play does not work after a failed recording")
        pg.click("#play")
        with pg.expect_download(timeout=40000):
            pg.click("#clip")
    b.close()
fails += errs
print("fails:", fails)
sys.exit(1 if fails else 0)
