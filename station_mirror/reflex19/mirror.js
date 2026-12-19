// Simulation-only inputs. No command route from here to the serial bridge.
let fixtureRun=false,twist,ticket='',epoch=0,fixture=null,proposal=null,detectWorker,detecting=false,lastScan=-1e4
let lastHand,synthetic=false,miss=0,previous=null,reference=null,lockTime=0,lastPose=null,offsetW=0
const clamp01=x=>Math.min(1,Math.max(0,x))
function cancelInput(){
 guide=false;samples=[];boxes=[];inFlight=false
 if(synthetic){
  fixture=anchor=fist=lastHand=null
  $('det').textContent='Synthetic example · webcam off'
 }
 epoch++;follow=false;ticket='';previous=null;synthetic=false;twist?.stop()
 $('example').disabled=false
}
function clearBottle(){
 halt();reference=fixture=proposal=anchor=fist=lastHand=null
 $('preview').hidden=!!stream;$('lock').disabled=true
 $('det').textContent='Show upright bottle or tap cap'
 for(const k of ['palm','fist','follow'])$(k).disabled=true
}
function background(){
 const cv=document.createElement('canvas');cv.width=80;cv.height=60
 const c=cv.getContext('2d',{willReadFrequently:true});c.drawImage(video,0,0,80,60)
 const x=Math.max(0,Math.min(68,Math.round(fixture.x*80)-6)),y=Math.max(0,Math.min(51,Math.round(fixture.body*60)-4))
 return c.getImageData(x,y,12,9).data
}
function observe(cv,c,now){
 if(armGuide){armGuide=false;resetGuide()}
 if(!fixture&&now-lastScan>325&&!detecting&&window.createImageBitmap&&detectWorker){
  lastScan=now;detecting=true
  createImageBitmap(video).then(img=>detectWorker.postMessage(img,[img])).catch(()=>{detecting=false})
 }
 if(fixture&&reference&&now-lockTime>300){
  lockTime=now;let b=background(),d=0
  for(let i=0;i<b.length;i+=4) d+=Math.abs(b[i]-reference[i])+Math.abs(b[i+1]-reference[i+1])+Math.abs(b[i+2]-reference[i+2])
  miss=d/(b.length*.75)>45?miss+1:0
  // A hand over the bottle changes this patch during normal use. Never wipe the saved
  // calibration here; only warn. Clear or tapping the cap is the explicit reset.
  if(miss>=6&&!guide){const near=lastHand&&now-stamp<400;if(!near){if(follow)halt();msg('Bottle view changed · tap the cap to reposition')};miss=0}
 }
 if(guide&&fixture){
  const y=!anchor ? .37 :!fist?Math.min(.83,anchor[0]+.21):anchor[0]
  c.fillStyle='#38baff26';c.fillRect(0,(y-.09)*cv.height,cv.width,.18*cv.height)
  c.strokeStyle='#71caffaa';c.strokeRect(0,(y-.09)*cv.height,cv.width,.18*cv.height)
 }
 let q=fixture||proposal
 if(!q)return
 if(!fixture&&!q.manual&&performance.now()-q.at>1800){proposal=null;$('lock').disabled=true;$('det').textContent='Tap cap or show bottle';return}
 c.lineWidth=3;c.strokeStyle=fixture?'#75ffca':'#64c9ff';c.setLineDash([9,5])
 if(q.box)c.strokeRect(...q.box)
 c.setLineDash([]);c.beginPath();c.ellipse(q.x*cv.width,q.y*cv.height,q.r*cv.width,q.r*cv.width*.7,0,0,Math.PI*2);c.stroke()
}
function skeleton(p,c,w,h){
 c.lineJoin='round';c.strokeStyle='#72deff';c.lineWidth=w*.005
 for(let a of [[0,1,2,3,4],[0,5,6,7,8],[5,9,10,11,12],[9,13,14,15,16],[13,17,18,19,20],[17,0]]){
  c.beginPath();for(let i of a)c.lineTo(p[i].x*w,p[i].y*h);c.stroke()
 }
 c.fillStyle='#99ffda';for(let k of p){c.beginPath();c.arc(k.x*w,k.y*h,w*.007,0,Math.PI*2);c.fill()}
}
function mirrorFrame(p,now,cv,c){
 if(synthetic&&cv.id==='bones')return
 const aspect=cv.width/cv.height
 if(!p||p.length!==21||p.some(k=>!Number.isFinite(k.x+k.y))){
  if(samples.length&&now-samples.at(-1).t>320)samples=[]
  if(inFlight){halt();msg('Tracking paused · reopen and press Follow')}
  if(guide&&fixture)promptPose(!anchor?'2 / 4 • Open palm high':!fist?'3 / 4 • Grip the cap':'4 / 4 • Reopen high')
  lastHand=null;$('follow').disabled=true
  if(follow){halt();msg('Tracking paused · reopen and press Follow')}
  return
 }
 skeleton(p,c,cv.width,cv.height)
 if(!fixture)return
 const pt=metrics(p.map(k=>[k.x*aspect,k.y]))
 // Finger reach relative to palm length stays usable when the knuckles foreshorten.
 if(!synthetic){
  const L=(i,j)=>Math.hypot((p[i].x-p[j].x)*aspect,p[i].y-p[j].y)
  const base=Math.max(.05,L(0,9),.85*L(5,17))
  const reach=[8,12,16,20].map(i=>L(0,i)/base)
  const pinch=L(4,8)/base
  pt[1]=.65*median(reach)+.35*Math.min(1.7,pinch)
 }
 if(follow&&lastHand&&Math.hypot(p[0].x-lastHand[0].x,p[0].y-lastHand[0].y)>.22){halt();msg('Hand jumped · reacquire');return}
 lastHand=p;points=pt;stamp=now
 $('palm').disabled=follow;$('fist').disabled=follow||!anchor
 $('follow').disabled=follow||!fist||pt[1]<anchor[1]-.15
 if(!follow){guideHand(p,pt,now,aspect);return}
 const w=twist.sample(p,now,aspect)
 if(w===null){halt();msg('Palm angle lost · reopen and press Follow');return}
 if(pending)return
 const next=gestureInput(pt,previous,anchor,fist,fixture)
 previous=next
 $('z').value=Math.round(next[0]*120);$('g').value=Math.round(next[1]*1000)
 $('w').value=Math.round(1000*Math.min(.49,Math.max(-.49,offsetW+w)))
 pending=true;manual(true).finally(()=>pending=false)
}
function gestureInput(pt,old,open,closed,q){
 const distance=Math.max(.08,closed[0]-open[0])
 const y=open[0]+.015+.255*(pt[0]-open[0])/distance
 const v=mapped([y,pt[1]],old)
 // A full closure is still requested by the operator, never by detector presence.
 return v.map(x=>x>.98?1:x<.02?0:x)
}
async function beginMirror(){
 if(!sim||!bottle||!fixture||!anchor||!fist||!lastHand)return
 let ver=++epoch;follow=false
 if(!await stopSession(true)||epoch!==ver)return
 let id=crypto.randomUUID()
 if(!await send('follow',{token:id})||ver!==epoch)return
 if(!synthetic&&(!lastHand||performance.now()-stamp>220||document.hidden||!document.hasFocus())){halt();return}
 fixtureRun=synthetic;ticket=id;twist.stop();twist.sign=$('flip').checked?-1:1
 previous=[+$('z').value/120,+$('g').value/1000];offsetW=+$('w').value/1000
 $('rotate').checked=true;$('w').disabled=false
 follow=true;msg(synthetic?'Synthetic landmarks · no camera':'Following · turn slowly, then regrip')
}
async function setupMirror(){
 document.body.classList.add('mirror')
 document.querySelector('.grid').prepend($('cam'))
 for(let k of ['guide','sense','options'])$(k).hidden=false
 $('limit').checked=true;$('limit').disabled=true;$('lock').disabled=true
 $('message').textContent='Start camera · confirm the cap before calibration'
 $('note').lastChild.textContent=' Orbit with drag · virtual lift · one-turn guide'
 $('keyline').textContent='Simulated contacts on the cap. Only the pad is instrumented on hardware.'
 const details=document.createElement('details');details.innerHTML='<summary>Manual controls</summary>'
 $('controls').before(details);details.append($('controls'))
 const charts=document.createElement('details');charts.innerHTML='<summary>Signal history & CSV</summary>'
 const sec=$('plot').parentElement;sec.before(charts);charts.append(sec)
 $('clear').onclick=clearBottle
 $('bones').onclick=e=>{
  const b=e.target.getBoundingClientRect(),x=1-(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height
  if(anchor&&fist&&!synthetic){
   halt();fixture=proposal={x,y,body:Math.min(.9,y+.22),r:.055,manual:true}
   miss=0;reference=background();$('det').textContent='Cap moved · calibration saved';return
  }
  clearBottle();resetGuide();proposal={x,y,body:Math.min(.9,y+.22),r:.055,manual:true}
  $('det').textContent='Manual cap · confirm if centred';$('lock').disabled=false;if(guide)$('lock').click()
 }
 $('lock').onclick=()=>{
  if(!proposal||!stream||(!proposal.manual&&performance.now()-proposal.at>1800))return
  fixture=proposal;reference=background();miss=0;lastHand=null
  $('lock').disabled=true;$('det').textContent='Fixed reference · '+(fixture.manual?'manual':'bottle detected, cap confirmed')
  samples=[];boxes=[]
  if(guide){promptPose('2 / 4 • Open palm high');msg('Show one open hand in the blue band. Tap the cap if the ring is wrong.')}
  else msg('Show open hand above cap · press Open palm')
 }
 $('palm').onclick=()=>{
  if(synthetic||!fixture||!lastHand||performance.now()-stamp>200)return
  samples=[];anchor=points;fist=null;msg('Close at cap height · press Fist')
 }
 $('fist').onclick=()=>{
  if(synthetic||!anchor||!lastHand||performance.now()-stamp>200)return
  if(anchor[1]-points[1]<.14||points[0]-anchor[0]<.08){msg('Move lower and close tighter · retry Fist');return}
  samples=[];fist=points;msg('Reopen high, wrist centred · press Follow')
 }
 $('follow').onclick=()=>{if(lastHand&&performance.now()-stamp<200){guide=false;beginMirror()}}
 $('flip').onchange=()=>{if(follow)halt()}
 addGuide();$('example').onclick=runExample
 try{
  detectWorker=new Worker('/bottle-worker.js')
  detectWorker.onmessage=({data:d})=>{
   detecting=false
   if(fixture||proposal?.manual||!stream)return
   if(d.error){$('det').textContent='Detector unavailable · tap cap';detectWorker.terminate();detectWorker=null;return}
   if(d.ambiguous){boxes=[];proposal=null;$('lock').disabled=true;$('det').textContent='Multiple bottles · tap one cap';if(guide)promptPose('Choose one bottle');return}
   if(!d.box){if(boxes.length&&performance.now()-boxes.at(-1).at>1800)boxes=[];if(guide)promptPose('1 / 4 • Show or tap cap');return}
   let {originX:x,originY:y,width:w,height:h}=d.box
   if(h<w||w<15)return
   proposal={x:(x+w/2)/video.videoWidth,y:(y+.065*h)/video.videoHeight,body:(y+.7*h)/video.videoHeight,r:w*.23/video.videoWidth,box:[x,y,w,h],at:performance.now()}
   Object.assign(proposal,refine(proposal.box))
   $('lock').disabled=false;$('det').textContent='Bottle '+percent(d.score)+' · estimated cap · tap to correct'
   stableBox(proposal,d.score)
  }
  detectWorker.onerror=()=>{$('det').textContent='Tap cap to mark manually'}
 }catch{}
 const {Twist}=await import('/twist.mjs');twist=new Twist()
 drawPreview(null)
}
function drawPreview(p){
 const cv=$('preview'),c=cv.getContext('2d')
 c.clearRect(0,0,480,330)
 c.fillStyle='#254763';c.beginPath();c.roundRect(196,233,88,122,23);c.fill()
 c.fillRect(218,205,44,50);c.fillStyle='#ffc26d';c.fillRect(211,188,58,29)
 c.strokeStyle='#55718c';c.lineWidth=2;c.setLineDash([6,6]);c.strokeRect(184,175,112,165);c.setLineDash([])
 c.fillStyle='#99bece';c.font='bold 17px monospace';c.fillText(p?'SYNTHETIC INPUT':'CAMERA GUIDE',16,28)
 if(!p){c.font='20px system-ui';c.fillText('Centre the cap here',148,148)}
 return [cv,c]
}
function panel(r){
 $('padforce').textContent=r.forces[0].toFixed(2)+' N'
 const loaded=Math.min(...r.forces)>.01
 let cue=r.free?(loaded?(r.rise>90?'Cap lifted':'Lift the cap'):'Thread released'):(r.auto?r.phase:!follow&&!r.running?(fixture?'Ready to follow':'Show bottle'):r.descent<105?'Lower hand':r.cmd<.85?'Grip the cap':!loaded?'Check contact':r.wrist<-24?'Open & unwind':'Turn wrist')
 if(r.sliding&&!r.free)cue='Contact sliding'
 if(r.phase==='Stalled'&&r.auto)cue='Cap still attached'
 if(!r.auto&&r.running&&!r.free&&loaded&&r.wrist>24)cue='Twist the other way'
 if(r.lost)cue='Tracking paused'
 if(guide&&stream&&!r.auto)cue=phaseText
 $('steady').hidden=!stream||r.auto||(!guide&&!fist)
 if(fist&&anchor&&!guide&&stream&&!r.auto){
  $('steady').value=1
  cue='✓ Calibrated · '+(follow?cue:inFlight?'Starting':'Reopen + Follow')
 }
 $('cue').textContent=cue
 $('cue').style.color=r.sliding?'#ffbe70':'#edf3f9'
 $('ring').style.background='conic-gradient(#69ecd0 '+clamp01(r.turn/360)*360+'deg,#344559 0deg)'
 $('ring').firstElementChild.textContent=r.free?'✓':Math.round(clamp01(r.turn/360)*100)+'%'

 $('status').textContent='SIMULATION  /  '+(r.auto?'AUTO':fixtureRun?'SYNTHETIC HAND':follow?($('assist').checked?'ASSIST':'MIRROR'):r.lost?'PAUSED':'MANUAL')
 $('capdata').textContent=(r.free?'Unthreaded':'Rotation')+' · '+Math.round(r.turn)+'°'+(r.auto?' · Stroke '+r.stroke:'')
 $('read').textContent=cue+'  ·  '+(r.limited?'Tactile limit':'Wrist '+Math.round(r.wrist)+'°')
 const cv=$('cut')
 if(cv.width!==640){
  cv.width=640;cv.height=302;cv.style.cssText='width:100%;height:auto;display:block;margin:5px 0'
  cv.nextElementSibling.textContent='Schematic · simulated pad travel. Smaller gap increases ideal capacitance.'
 }
 const c=cv.getContext('2d'),d=clamp01(r.pad/.4)*62
 c.clearRect(0,0,640,302)
 function rect(x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h)}
 function label(x,y,s,col){c.fillStyle=col;c.font='600 25px system-ui';c.fillText(s,x,y)}
 rect(0,0,640,302,'#0e1926')
 rect(26,64+d,316,19,'#9baabf')
 for(let x=36;x<330;x+=26)rect(x,56+d,16,9,'#9baabf')
 rect(80,83+d,208,15,'#2c9881');rect(80,98+d,208,7,'#ffbd63')
 rect(80,105+d,208,124-d,'rgba(88,226,201,'+(.08+d/300)+')')
 rect(80,229,208,7,'#ffbd63');rect(80,236,208,19,'#23866f')
 rect(26,255,316,12,'#6d829c')
 for(let x of [52,316]){
  c.strokeStyle='#b6cadc';c.lineWidth=4;c.beginPath()
  for(let j=0;j<=14;j++)c.lineTo(x+(j===0||j===14?0:j%2?12:-12),83+d+j*(172-d)/14)
  c.stroke()
 }
 c.strokeStyle='#73ffe1';c.lineWidth=3;c.beginPath()
 for(let y of [110+d,224]){c.moveTo(171,y);c.lineTo(197,y)}
 c.moveTo(184,110+d);c.lineTo(184,224);c.stroke()
 label(23,35,'Pad travel   '+Math.max(0,r.pad).toFixed(2)+' mm','#abffe7')
 label(363,81+d,'Moving pad','#c9d7e8')
 label(363,111+d,'Ground plate','#ffbd63')
 label(363,178+d*.48,'Air gap','#73ffe1')
 label(363,248,'Sense plate','#ffbd63')
 label(363,280,'Fixed PCB','#7ee6bd')
}
// Synthetic 21-point hand, isolated from actual camera acquisition.
function exampleHand(t,lift){
 const u=Math.max(0,t-1.7)%4.6, ramp=(a,b)=>clamp01((u-a)/b)
 let grip=ramp(0,.34)-ramp(2.55,.35),w=.49*clamp01(t/.85)-.98*ramp(.72,1.58)+.98*ramp(3.02,1.5)
 let y=.31+.27*clamp01(t/1.1)
 if(lift){grip=1;w=lift.w;y=.58-.25*clamp01((t-lift.time)/1.2)}
 const p=[[0,.09]],a=480/330
 for(let j=0;j<5;j++){
  let x=[-.125,-.07,0,.035,.07][j]
  for(let k=0;k<4;k++)p.push([x*(1+k*.045),j===0?.05-k*.045:(-.045-k*(.054-.055*grip))])
 }
 return p.map(([x,b])=>({x:.5+(x*Math.cos(w)-b*Math.sin(w))/a,y:y+x*Math.sin(w)+b*Math.cos(w)}))
}
async function runExample(){
 if(!bottle||!sim||!twist)return
 if(stream)$('enable').click()
 clearBottle()
 const gate=epoch;if(!await send('reset')||epoch!==gate)return
 $('flip').checked=false;$('assist').checked=true
 $('z').value=$('w').value=$('g').value=0
 fixtureRun=true;$('example').disabled=true;synthetic=true;fixture={manual:true}
 $('det').textContent='Test input · fixed virtual bottle'
 const met=p=>metrics(p.map(k=>[k.x*480/330,k.y]))
 lastHand=exampleHand(0);anchor=met(lastHand);fist=met(exampleHand(2.2))
 await beginMirror()
 const v=epoch;let lift=null,started=false
 function frame(){
  if(v!==epoch||!synthetic||!follow)return
  if(latest.time<.3)started=true
  let t=started?latest.time:0
  if(started&&latest.free&&!lift)lift={time:t,w:+$('w').value/1000}
  if((lift&&t>lift.time+3.6)||t>54){halt();msg('Synthetic trial ended · Reset to repeat');return}
  const p=exampleHand(t,lift)
  mirrorFrame(p,performance.now(),...drawPreview(p))
  $('palm').disabled=$('fist').disabled=$('follow').disabled=true
  setTimeout(frame,35)
 }
 frame()
}

// Camera calibration only. Run a single guided pass per explicit camera start.
let guide=false,armGuide=false,samples=[],boxes=[],phaseText='',inFlight=false
function promptPose(t,v=0){
 phaseText=t
 $('cue').textContent=t
 $('steady').value=clamp01(v)
}
function resetGuide(){
 boxes=[];samples=[];inFlight=false
 guide=!!$('guided')?.checked
 promptPose('1 / 4 • Centre bottle')
 msg('Keep the entire upright bottle in view. Tap the cap to correct.')
}
function refine(box){
 // Estimate the neck centre from paired side edges on several top rows.
 const [x,y,w,h]=box
 let point={x:(x+w/2)/video.videoWidth,y:(y+h*.065)/video.videoHeight}
 if(x<1||y<1||w<22||h<50)return point
 let cv=document.createElement('canvas');cv.width=80;cv.height=24
 let c=cv.getContext('2d');c.drawImage(video,x,y,w,h*.14,0,0,80,24)
 let a=c.getImageData(0,0,80,24).data,centres=[]
 for(let j=3;j<19;j++){
  let edge=(i)=>{let k=4*(80*j+i);return Math.max(...[0,1,2].map(b=>Math.abs(a[k+b-8]-a[k+b+8])))}
  function strongest(l,r){let n=l;for(let i=l+1;i<=r;i++)if(edge(i)>edge(n))n=i;return n}
  let l=strongest(6,33),r=strongest(46,73)
  if(Math.min(edge(l),edge(r))>35&&r-l<58)centres.push((l+r)/2)
 }
 if(centres.length>=7){
  let m=median(centres)
  if(centres.filter(x=>Math.abs(x-m)<4).length>=7)point.x=(x+w*m/80)/video.videoWidth
 }
 return point
}
function median(a){let b=[...a].sort((x,y)=>x-y);return b[Math.floor(b.length/2)]}
function stableBox(q,score){
 if(!guide||!stream||fixture||synthetic||latest.auto||document.hidden)return
 if(score<.4||q.box[3]<video.videoHeight*.18||q.box[1]<2||q.y<.12){
  boxes=[];promptPose(q.y<.12?'Lower bottle in frame':'Move bottle closer');return
 }
 let a=boxes[0]
 if(a&&(Math.hypot(q.x-a.x,q.y-a.y)>.065||Math.abs(q.r/a.r-1)>.38||q.at-boxes.at(-1).at>1900))boxes=[]
 boxes.push(q);promptPose('Hold bottle still',boxes.length/3)
 if(boxes.length>=3){
  proposal={...q,x:median(boxes.map(b=>b.x)),y:median(boxes.map(b=>b.y))}
  $('lock').click()
 }
}
function guideHand(p,pt,t,aspect){
 if(!guide||inFlight||!stream||!fixture||synthetic||follow||latest.auto||document.hidden||!document.hasFocus()||!twist)return
 let x=[0,5,9,13,17].reduce((s,i)=>s+p[i].x,0)/5
 const dist=(a,b)=>Math.hypot(aspect*(p[a].x-p[b].x),p[a].y-p[b].y)
 const width=dist(5,17),straight=[8,12,16,20].filter(i=>dist(0,i)>dist(0,i-2)+width*.22).length
 const reject=reason=>{if(samples.length&&t-samples.at(-1).t>290)samples=[];promptPose(reason)}
 if(p.some(k=>k.x<.008||k.y<.008||k.x>.992||k.y>.992))return reject('Fit your full hand in view')
 if(width<.046)return reject('Face palm to camera')
 if(!anchor||fist){
  if(straight<3||pt[1]<.94)return reject('Spread your fingers')
  if(pt[0]>.58||fist&&pt[0]>anchor[0]+.06)return reject('Raise hand to blue band')
  if(fist&&pt[1]<anchor[1]-Math.min(.15,(anchor[1]-fist[1])*.45))return reject('Reopen hand fully')
 }else{

  if(pt[0]-anchor[0]<.08||pt[0]-anchor[0]>.52)return reject('Lower hand slightly')
  if(anchor[1]-pt[1]<Math.max(.14,anchor[1]*.10))return reject('Curl fingers around cap')
 }
 if(samples.length&&t-samples.at(-1).t>330)samples=[]
 samples.push({x,y:pt[0],g:pt[1],t})
 samples=samples.filter(o=>t-o.t<1050)
 const my=median(samples.map(o=>o.y)),mg=median(samples.map(o=>o.g))
 samples=samples.filter(o=>Math.abs(o.y-my)<.052&&Math.abs(o.g-mg)<.30)
 if(!samples.length)return
 const f=Math.min((t-samples[0].t)/620,samples.length/5)
 promptPose(!anchor?'2 / 4 • Hold open':!fist?'3 / 4 • Hold grip':'4 / 4 • Hold to start',f)
 if(f<1)return
 let pose=[median(samples.map(a=>a.y)),median(samples.map(a=>a.g))]
 samples=[]
 if(!anchor){anchor=pose;promptPose('3 / 4 • Grip the cap');msg('Pinch or cup the cap lightly. If the bottle hides your fingers, hold the same shape beside it.')}
 else if(!fist){fist=pose;promptPose('4 / 4 • Reopen high');msg('Reopen in your starting position. Hold steady to begin.')}
 else{
  guide=false;inFlight=true;promptPose('✓ Calibrated · Follow active (Clear to redo)',1)
  beginMirror().finally(()=>{inFlight=false})
 }
}
function addGuide(){
 $('cue').insertAdjacentHTML('afterend','<progress id="steady" max="1" value="0"></progress>')
 $('enable').insertAdjacentHTML('beforebegin','<label style="margin:0"><input id="guided" type="checkbox" checked> Auto calibrate</label>')
 $('options').querySelector('p').textContent='Tap the cap if missed. Clear restarts calibration.'
 $('enable').textContent='Start camera'
 $('cue').style.fontSize='17px'

 $('enable').addEventListener('click',()=>{armGuide=!stream},{capture:true})
 $('guided').onchange=()=>{clearBottle();if(stream)resetGuide()}
 $('clear').onclick=()=>{clearBottle();if(stream)resetGuide()}
}
