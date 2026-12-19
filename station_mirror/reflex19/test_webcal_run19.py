"""Fake video and injected landmarks to exercise camera UI and failure handling."""

from playwright.sync_api import sync_playwright
import os

with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROME") or None,
        args=[
            "--no-sandbox",
            "--enable-unsafe-swiftshader",
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
        ],
    )
    p = b.new_page(viewport={"width": 1366, "height": 768})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto("http://127.0.0.1:8765")
    p.wait_for_function("parts.length>35")
    if not p.evaluate("bottle"):
        p.click("#bottle")
    p.wait_for_function("bottle && !!twist && parts.length>35")
    p.click("#enable")
    p.wait_for_function("!!stream && !detecting && lastScan>0")
    assert p.evaluate("!!detectWorker && !fixture && !follow")
    print("Bottle model negative control, no auto-follow OK")
    p.evaluate("""()=>{lock.disabled=false;for(let t of [0,370,740])stableBox({x:.5,y:.61,body:.85,r:.05,box:[250,260,90,400],at:performance.now()},.9)
    reference=null;window.ph=0;tracker.detect=async()=>ph<0?null:exampleHand(ph)}""")
    p.evaluate("()=>{detectWorker.onmessage({data:{ambiguous:true}});}")
    for stage in ['!!anchor','!!fist','follow','!follow']:
        p.wait_for_timeout(1600)
        print(stage,p.evaluate("[cue.textContent,!!fixture,guide,anchor,fist,follow,document.hasFocus(),points]"))
        p.wait_for_function(stage,timeout=4000)
        p.evaluate('ph='+{'!!anchor':'1.85','!!fist':'0','follow':'-1','!follow':'0'}[stage])
    p.wait_for_timeout(1300)
    assert not p.evaluate('follow')
    assert p.evaluate("!!fixture && !!anchor && !!fist && !steady.hidden && steady.value===1")
    p.evaluate("()=>{const box=bones.getBoundingClientRect();bones.dispatchEvent(new MouseEvent('click',{clientX:box.left+15,clientY:box.top+20}))}")
    p.wait_for_timeout(350)
    assert p.evaluate("!!fixture && !!anchor && !!fist && !follow")
    p.click("#follow")
    p.wait_for_function("follow",timeout=3000)
    p.evaluate("ph=-1")
    p.wait_for_function("!follow",timeout=3000)
    p.evaluate("ph=0")
    p.wait_for_timeout(700)
    assert p.evaluate("!follow && !!fist && !steady.hidden")
    p.click("#clear")
    p.evaluate("()=>{detectWorker.onmessage({data:{ambiguous:true}});}")
    assert p.evaluate("!fist&&!anchor&&!fixture&&!follow&&!proposal")
    assert not errors,errors
    print("PASS · partial curl, saved anchors, retry, loss, ambiguous bottle and clear")
