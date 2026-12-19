// Simulation-only inputs. No command route from here to the serial bridge.
let fixtureRun=false,twist,ticket='',epoch=0,fixture=null,proposal=null,detectWorker,detecting=false,lastScan=-1e4
let lastHand,synthetic=false,miss=0,previous=null,reference=null,lockTime=0,lastPose=null,offsetW=0
const clamp01=x=>Math.min(1,Math.max(0,x))
function cancelInput(){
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
 if(!fixture&&now-lastScan>450&&!detecting&&window.createImageBitmap&&detectWorker){
  lastScan=now;detecting=true
  createImageBitmap(video).then(img=>detectWorker.postMessage(img,[img])).catch(()=>{detecting=false})
 }
 if(fixture&&reference&&now-lockTime>300){
  lockTime=now;let b=background(),d=0
  for(let i=0;i<b.length;i+=4) d+=Math.abs(b[i]-reference[i])+Math.abs(b[i+1]-reference[i+1])+Math.abs(b[i+2]-reference[i+2])
  miss=d/(b.length*.75)>45?miss+1:0
  if(miss>=3){clearBottle();msg('Bottle patch changed · confirm again');miss=0;return}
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
  lastHand=null;$('follow').disabled=true
  if(follow){halt();msg('Tracking paused · reopen and press Follow')}
  return
 }
 skeleton(p,c,cv.width,cv.height)
 if(!fixture)return
 const pt=metrics(p.map(k=>[k.x*aspect,k.y]))
 if(follow&&lastHand&&Math.hypot(p[0].x-lastHand[0].x,p[0].y-lastHand[0].y)>.22){halt();msg('Hand jumped · reacquire');return}
 lastHand=p;points=pt;stamp=now
 $('palm').disabled=follow;$('fist').disabled=follow||!anchor
 $('follow').disabled=follow||!fist||pt[1]<anchor[1]-.15
 if(!follow)return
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
 if(!await send('STOP')||epoch!==ver)return
 let id=crypto.randomUUID()
 if(!await send('follow',{token:id})||ver!==epoch)return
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
  clearBottle();proposal={x,y,body:Math.min(.9,y+.22),r:.055,manual:true}
  $('det').textContent='Manual cap · confirm if centred';$('lock').disabled=false
 }
 $('lock').onclick=()=>{
  if(!proposal||!stream||(!proposal.manual&&performance.now()-proposal.at>1800))return
  fixture=proposal;reference=background();miss=0;lastHand=null
  $('lock').disabled=true;$('det').textContent='Fixed reference · '+(fixture.manual?'manual':'bottle detected, cap confirmed')
  msg('Show open hand above cap · press Open palm')
 }
 $('palm').onclick=()=>{
  if(synthetic||!fixture||!lastHand||performance.now()-stamp>200)return
  anchor=points;fist=null;msg('Close at cap height · press Fist')
 }
 $('fist').onclick=()=>{
  if(synthetic||!anchor||!lastHand||performance.now()-stamp>200)return
  if(anchor[1]-points[1]<.25||points[0]-anchor[0]<.08){msg('Move lower and close tighter · retry Fist');return}
  fist=points;msg('Reopen high, wrist centred · press Follow')
 }
 $('follow').onclick=()=>{if(lastHand&&performance.now()-stamp<200)beginMirror()}
 $('flip').onchange=()=>{if(follow)halt()}
 $('example').onclick=runExample
 try{
  detectWorker=new Worker('/bottle-worker.js')
  detectWorker.onmessage=({data:d})=>{
   detecting=false
   if(fixture||proposal?.manual||!stream)return
   if(d.error){$('det').textContent='Detector unavailable · tap cap';detectWorker.terminate();detectWorker=null;return}
   if(!d.box)return
   let {originX:x,originY:y,width:w,height:h}=d.box
   if(h<w||w<15)return
   proposal={x:(x+w/2)/video.videoWidth,y:(y+.065*h)/video.videoHeight,body:(y+.7*h)/video.videoHeight,r:w*.23/video.videoWidth,box:[x,y,w,h],at:performance.now()}
   $('lock').disabled=false;$('det').textContent='Bottle '+percent(d.score)+' · estimated cap · tap to correct'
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
 $('cue').textContent=cue
 $('cue').style.color=r.sliding?'#ffbe70':'#edf3f9'
 $('ring').style.background='conic-gradient(#69ecd0 '+clamp01(r.turn/360)*360+'deg,#344559 0deg)'
 $('ring').firstElementChild.textContent=r.free?'✓':Math.round(clamp01(r.turn/360)*100)+'%'
 
 $('status').textContent='SIMULATION  /  '+(r.auto?'AUTO':fixtureRun?'SYNTHETIC HAND':follow?($('assist').checked?'ASSIST':'MIRROR'):r.lost?'PAUSED':'MANUAL')
 $('capdata').textContent=(r.free?'Unthreaded':'Rotation')+' · '+Math.round(r.turn)+'°'+(r.auto?' · Stroke '+r.stroke:'')
 $('read').textContent=cue+'  ·  '+(r.limited?'Tactile limit':'Wrist '+Math.round(r.wrist)+'°')
 const c=$('cut').getContext('2d'),d=clamp01(r.pad/.4)*62
 c.clearRect(0,0,540,272);c.font='bold 20px system-ui'
 c.fillStyle='#72ebcf';c.fillRect(85,207,370,21);c.fillStyle='#ffbb62';c.fillRect(87,199,366,8)
 c.fillStyle='#a9b9d0';c.fillRect(56,44+d,428,21);c.fillStyle='#78deca';c.fillRect(125,65+d,290,18)
 c.fillStyle='#ffbb62';c.fillRect(125,83+d,290,8)
 c.fillStyle='#dcebf7';c.fillText('Moving ground',185,30+d);c.fillText('Fixed sense PCB',182,257)
 c.strokeStyle='#97b5ca';c.lineWidth=4
 for(let x of [97,443]){c.beginPath();for(let j=0;j<=12;j++)c.lineTo(x+(j%2?14:-14),65+d+j*(134-d)/12);c.stroke()}
 c.fillStyle='rgba(87,231,199,'+(.07+d/200)+')';c.fillRect(125,91+d,290,108-d)
 c.fillStyle='#99f6df';c.fillText(d>8?'Gap closing':'Air gap',211,154+d/2)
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
