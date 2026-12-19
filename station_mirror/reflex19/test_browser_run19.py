import os
os.makedirs('verification',exist_ok=True)
from playwright.sync_api import sync_playwright
import sys,time
fw=sys.argv[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME') or None,args=['--no-sandbox','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--use-fake-device-for-media-stream'])
 p=b.new_page(viewport={'width':1366,'height':768})
 p.set_default_timeout(9500)
 errors=[]
 p.on('response',lambda r:print('ERROR',r.request.post_data,r.text()) if r.status==400 else None)
 p.on('pageerror',lambda e: (errors.append(str(e)),print('Error',e)))
 p.on('console',lambda msg: print(msg.text[:140]) if msg.type=='error' else None)
 def wait(q,ms=9500):p.wait_for_function(q,timeout=ms)
 def look(tag):
  print(tag,p.evaluate("[document.hasFocus(),latest.time,latest.reason,latest.auto,latest.turn,latest.lost,document.getElementById('error').textContent,parts.length]"))
  p.screenshot(path='verification/'+tag+'.png')
 def click(q):p.locator(q).first.click()
 p.goto('http://127.0.0.1:8765')
 wait("latest.mode==='simulation'")
 p.wait_for_timeout(550)
 look(fw)
 if fw=='normal':
  click('#enable');wait("document.getElementById('message').textContent.includes('unavailable')");print("Camera denied OK")
  click('#sc_egg');wait("latest.kind==='egg' && parts.length>35")
  click('[data-a=demo]');wait('latest.auto && latest.time>2')
  look('eggProtected');assert not p.evaluate('latest.broken')
  click('#tactile');wait("latest.tactile===false")
  click('[data-a=demo]');wait('latest.broken');look('eggCrack')
  click('#bottle');wait('bottle && !!twist && parts.length>35')
  for i in range(2):
   click('[data-a=fast]');wait('latest.auto && latest.turn>360 && latest.free && latest.rise>80',32000)
   look('capEnd'+str(i));click('#capnav [data-a=reset]');wait('!latest.auto && latest.turn<1')
  click('#back');wait('!bottle && latest.kind==="cylinder"')
 elif fw=='demo':
  click('#calbegin');wait('latest.source_pad.cal!==null')
  click('#gradual');wait('latest.cmd>.24')
  click('#simpress');wait('latest.source_pad.latched')
  p.wait_for_timeout(750);look('latched');assert p.evaluate('latest.request>latest.cmd+.04')
  click('#simpress');p.wait_for_timeout(400);assert p.evaluate('latest.source_pad.latched')
  click('#ungrip');wait('latest.cmd<.01 && !latest.source_pad.latched')
  print('Open, release OK')
  click('#gradual');wait('latest.cmd>.02');p.keyboard.press('Space');wait('latest.paused');print('Global stop OK')
 assert not errors,errors
