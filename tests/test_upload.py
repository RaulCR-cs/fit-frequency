# a photo the browser can't open has to say so and name the picture still on the card.
# usage: python tests/test_upload.py index.html
import sys, pathlib
from playwright.sync_api import sync_playwright

COUNT = """() => { window.__open = new Set();
  const make = URL.createObjectURL.bind(URL), drop = URL.revokeObjectURL.bind(URL);
  URL.createObjectURL = b => { const u = make(b); window.__open.add(u); return u };
  URL.revokeObjectURL = u => { window.__open.delete(u); drop(u) } }"""
BROKEN = {"name": "fit.jpg", "mimeType": "image/jpeg", "buffer": b"not a picture"}
GOOD = pathlib.Path("og.png").resolve()

page = pathlib.Path(sys.argv[1]).resolve().as_uri()
fails = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
    pg.evaluate(COUNT)

    def pick(f, starts):
        pg.set_input_files("#file", f); pg.wait_for_timeout(600)
        hint = pg.inner_text("#hint")
        if not hint.startswith(starts): fails.append(f"hint should start {starts!r}, got {hint!r}")
        if pg.evaluate("__open.size"): fails.append(f"{starts!r}: photo address never released")
        if pg.evaluate("document.getElementById('file').value"): fails.append(f"{starts!r}: same file can't be picked again")

    pick(BROKEN, "That photo wouldn't open. The sample fit is still showing.")
    pick(GOOD, "Your fit.")
    pick(BROKEN, "That photo wouldn't open. Your last photo is still showing.")
    pick(GOOD, "Your fit.")
    b.close()
fails += errs
print("fails:", fails)
sys.exit(1 if fails else 0)
