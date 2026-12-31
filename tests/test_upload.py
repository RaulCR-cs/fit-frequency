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

    # a photo picked before the sample has drawn must not be painted over by it
    late = b.new_page(); late.on("pageerror", lambda e: errs.append(str(e)))
    late.add_init_script("Object.defineProperty(document.fonts,'ready',{get:()=>new Promise(r=>(window.__fonts=window.__fonts||[]).push(r))})")
    late.goto(page); late.wait_for_function("!!window.__fonts")
    late.set_input_files("#file", GOOD); late.wait_for_timeout(600)
    late.evaluate("__fonts.forEach(r=>r())"); late.wait_for_timeout(600)
    if not late.inner_text("#hint").startswith("Your fit."): fails.append(f"sample replaced the upload: {late.inner_text('#hint')!r}")

    # a slow first photo must not replace the one picked after it
    two = b.new_page(); two.on("pageerror", lambda e: errs.append(str(e)))
    two.goto(page); two.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
    two.evaluate("""() => { window.__held = []; const d = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
      Object.defineProperty(HTMLImageElement.prototype,'src',{configurable:true,get:d.get,
        set(v){ if(v.startsWith('blob:') && !__held.length) __held.push([this,v]); else d.set.call(this,v) }});
      window.__release = () => d.set.call(__held[0][0], URL.createObjectURL(window.__first)) }""")
    two.evaluate("async () => { const c=document.createElement('canvas'); c.width=c.height=40; window.__first=await new Promise(r=>c.toBlob(r)) }")
    two.set_input_files("#file", GOOD); two.set_input_files("#file", GOOD); two.wait_for_timeout(600)
    two.evaluate("__release()"); two.wait_for_timeout(600)
    width = two.evaluate("__ff.state().photo.width")
    if width == 40: fails.append("older photo replaced the newer one")
    b.close()
fails += errs
print("fails:", fails)
sys.exit(1 if fails else 0)
