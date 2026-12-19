import os
os.makedirs('verification',exist_ok=True)
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME') or None,args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1366,'height':768},offline=True)
 errors=[]
 p.on("pageerror",lambda e:errors.append(str(e)))
 p.goto(Path('station/reflex.html').resolve().as_uri())
 print(p.title(),p.evaluate('document.body.scrollHeight'),errors)
 p.screenshot(path='verification/overview.png')
 assert int(p.inner_text('#cm'))<int(p.inner_text('#rq'))
 p.click('#end');assert p.inner_text('#mark')=='DISARMED'
 p.click('#play');p.wait_for_timeout(500);p.click('#play')
 assert p.inner_text('#mark')=='CALIBRATING'
 p.click('#jump');assert p.inner_text('#mark')=='TACTILE LIMIT'
 p.click('#mode2');p.screenshot(path='verification/paired.png')
 assert p.inner_text('#state0')=='Intact in model' and p.inner_text('#state1')=='Threshold crossed'
 p.click('#eggplay');p.wait_for_timeout(200);assert p.inner_text('#state1')=='Intact in model'
 with p.expect_download() as download:
  p.click('#save')
 assert not errors, errors
 print('Offline page, contact, disarm, playback, egg comparison, data download passed')
