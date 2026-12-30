# records a 15s house clip in headless chromium and saves it. usage: python tests/test_clip.py index.html <out_dir>
import sys, pathlib
from playwright.sync_api import sync_playwright
page_path = pathlib.Path(sys.argv[1]).resolve().as_uri(); out = pathlib.Path(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_page(viewport={"width":1280,"height":900}, accept_downloads=True)
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type=="error" and errs.append(m.text))
    pg.goto(page_path); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
    print("offline render rnb:", pg.evaluate("__ff.render(4)"))
    pg.click("[data-g=house]")
    print("house state:", pg.evaluate("(()=>{const s=__ff.state();return [s.title,s.bpm]})()"))
    with pg.expect_download(timeout=40000) as dl:
        pg.click("#clip"); pg.wait_for_timeout(4000)
        print("mid: play disabled =", pg.evaluate("document.getElementById('play').disabled"))
    d = dl.value; f = out/d.suggested_filename; d.save_as(f); pg.wait_for_timeout(300)
    print("file:", f.name, f.stat().st_size, "| play disabled after =", pg.evaluate("document.getElementById('play').disabled"), "| note:", pg.inner_text("#copied"))
    pg.click("#play"); pg.wait_for_timeout(500); print("play after clip:", pg.inner_text("#play")); pg.click("#play")
    # nothing may change the photo or the song while a clip records
    pg.click("#mapBtn"); pg.wait_for_function("!document.getElementById('lmap').hidden", timeout=90000)
    before = pg.evaluate("JSON.stringify(__ff.state())")
    with pg.expect_download(timeout=40000):
        pg.click("#clip"); pg.wait_for_timeout(1500)
        open_ = pg.evaluate("[...document.querySelectorAll('#file,#wall,#bside,#mapBtn,#genres .chip,#mapGrid .sq,#mapSides .side')].filter(e=>!e.disabled).map(e=>e.id||e.textContent.trim()||e.className)")
        chooser = []; pg.on("filechooser", lambda f: chooser.append(f))
        pg.click("label.up", force=True); pg.click("[data-g=trap]", force=True); pg.click("#wall", force=True); pg.wait_for_timeout(300)
        same = pg.evaluate("JSON.stringify(__ff.state())") == before
        print("mid: still enabled =", open_[:6], len(open_), "| file picker opened =", bool(chooser), "| song unchanged =", same)
        if open_ or chooser or not same: errs.append("an input could change the clip mid recording")
    pg.wait_for_timeout(300)
    if pg.evaluate("[...document.querySelectorAll('#file,#wall,#mapBtn,#genres .chip')].some(e=>e.disabled)"): errs.append("inputs stayed off after the clip")
    # leaving the tab freezes the picture, so the clip is dropped with a note
    saved = []; pg.on("download", lambda d: saved.append(d))
    pg.click("#clip"); pg.wait_for_timeout(1500)
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
    pg.wait_for_timeout(1500)
    label, note = pg.inner_text("#clip"), pg.inner_text("#copied")
    print("hidden tab:", label, "|", note, "| saved:", len(saved))
    if label != "Save 15s clip" or "left the tab" not in note or saved: errs.append("recording carried on in a hidden tab")
    pg.evaluate("delete document.hidden")
    # the 15 seconds must end even if the browser stops drawing frames
    pg.reload(); pg.wait_for_function("document.getElementById('compl').textContent.length>20", timeout=15000)
    pg.evaluate("window.requestAnimationFrame=()=>0")
    try:
        with pg.expect_download(timeout=22000): pg.click("#clip")
        print("no frames: clip still saved")
    except Exception:
        errs.append("no frames: the recording never stopped"); print(errs[-1])
    print("errors:", errs); b.close()
sys.exit(1 if errs else 0)  # fail the run on any page error
