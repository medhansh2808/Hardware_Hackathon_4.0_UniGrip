'use strict';
const $=s=>document.getElementById(s), T=window.THREE, percent=n=>Math.round(n*100)+'%';
let key,sim=false,latest={},hist=[],busy=false,follow=false,held=false,stream,tracker,points,stamp=0,anchor,fist,tick=-1,parts=[],markers=[],render=()=>{},pending=false;
function error(msg){$('error').textContent=msg}
async function send(c,fields={}){
 try{
  const res=await fetch('/control',{method:'POST',headers:{'X-Lab':key},body:JSON.stringify({c,...fields}),signal:AbortSignal.timeout(350)});
  if(!res.ok)throw Error((await res.json()).error||'Request refused');
  error('');return true
 }catch(e){follow=held=false;error(String(e));return false}
}
async function graphics(geoms){
 const meshes=await (await fetch('/mesh')).json(),el=$('scene'),gl=new T.WebGLRenderer({antialias:false,alpha:true}),scene=new T.Scene(),cam=new T.PerspectiveCamera(36,1,.005,3);
 gl.setPixelRatio(Math.min(devicePixelRatio,1));el.append(gl.domElement)
 for(let [i,g] of geoms.entries()){
  if(g.n==='table'||!g.n){parts.push(null);continue}
  let geo=new T.BufferGeometry()
  if(g.mesh>=0){
   let x=meshes[g.mesh];geo.setAttribute('position',new T.Float32BufferAttribute(x.v,3));geo.setIndex(x.f);geo.computeVertexNormals()
  }else{geo=new T.CylinderGeometry(g.size[0],g.size[0],g.size[1]*2,64);geo.rotateX(Math.PI/2)}
  const obj=new T.Mesh(geo,new T.MeshStandardMaterial({color:new T.Color(...g.rgba.slice(0,3)),side:T.DoubleSide,roughness:.58,metalness:.18}));
  if(g.n==='neck'||g.n==='bottle'){
   const line=new T.Mesh(new T.BoxGeometry(.0006,.003,g.size[1]*2),new T.MeshBasicMaterial({color:0x8fffe1}))
   line.position.x=g.size[0];obj.add(line)
  }
  if(g.n==='part'){
   // Visual witness stripe only, no changes to collision geometry.
   const paint=new T.MeshBasicMaterial({color:0x182539})
   let mark=new T.Mesh(new T.BoxGeometry(.023,.003,.0005),paint);mark.position.set(.011,0,g.size[1]);obj.add(mark)
   mark=new T.Mesh(new T.BoxGeometry(.0005,.003,g.size[1]*2),paint);mark.position.x=g.size[0];obj.add(mark)
  }
  obj.matrixAutoUpdate=false;scene.add(obj);parts.push(obj)
 }
 let grid=new T.GridHelper(.64,32,0x5d7891,0x324354);grid.rotation.x=Math.PI/2;if(bottle)grid.position.z=-.095;scene.add(grid)
 scene.add(new T.AmbientLight(0xffffff,.78));let light=new T.DirectionalLight(0xfff8ec,1.65);light.position.set(.5,-.7,.9);scene.add(light)
 let yaw=-.95,tilt=.26,dist=bottle?.52:.49,drag=false;
 el.onpointerdown=e=>{drag=true;el.setPointerCapture(e.pointerId)};el.onpointerup=el.onpointercancel=()=>drag=false
 el.onpointermove=e=>{if(drag){yaw-=e.movementX*.01;tilt=Math.max(.01,Math.min(1.5,tilt+e.movementY*.008))}}
 el.onwheel=e=>{e.preventDefault();dist=Math.max(.18,Math.min(.85,dist+.00045*e.deltaY))}
 new ResizeObserver(()=>{gl.setSize(el.clientWidth,el.clientHeight);cam.aspect=el.clientWidth/el.clientHeight;cam.updateProjectionMatrix()}).observe(el)
 const focus=bottle?.081:.133
 let frames=[],clock=0,origin=0,fps=0,prev=0
 const rot=new T.Matrix4(),unit=new T.Vector3(1,1,1)
 function receive(r){
  if(!r.pose||r.pose.length!==parts.length)return
  const t=performance.now()
  if(!frames.length||r.time<frames.at(-1).time||r.time-frames.at(-1).time>.2){
   frames=[];origin=t-1000*r.time/r.speed;clock=r.time
  }
  if(frames.at(-1)?.time===r.time)return
  frames.push({time:r.time,spots:r.spots,poses:r.pose.map(([x,y,z,...a])=>{
   rot.set(...a.slice(0,3),0,...a.slice(3,6),0,...a.slice(6),0,0,0,0,1)
   return [new T.Vector3(x,y,z),new T.Quaternion().setFromRotationMatrix(rot).normalize()]
  })})
  if(frames.length>10)frames.shift()
  origin=origin*.88+(t-r.time*1000/r.speed)*.12
 }
 function animate(t){
  requestAnimationFrame(animate)
  if(!frames.length||document.hidden)return
  clock=Math.max(clock,Math.min(frames.at(-1).time,(t-origin-48)*(latest.speed||1)/1000))
  while(frames.length>2&&frames[1].time<=clock)frames.shift()
  let a=frames[0],b=frames[1]||a,k=Math.min(1,Math.max(0,(clock-a.time)/(b.time-a.time||1)))
  for(let i=0;i<parts.length;i++){
   let o=parts[i];if(!o)continue
   o.position.copy(a.poses[i][0]).lerp(b.poses[i][0],k)
   o.quaternion.copy(a.poses[i][1]).slerp(b.poses[i][1],k)
   o.matrix.compose(o.position,o.quaternion,unit);o.matrixWorldNeedsUpdate=true
  }
  markers.forEach(m=>m.visible=false)
  a.spots.forEach(([x,y,z,f],i)=>{
   if(!markers[i]){
    let m=new T.Mesh(new T.SphereGeometry(.0023,10,8),new T.MeshBasicMaterial({transparent:true,opacity:.83,depthTest:false}))
    m.renderOrder=2;markers.push(m);scene.add(m)
   }
   let m=markers[i];m.position.set(x,y,z);m.visible=f>.005;m.material.color.setRGB(1,Math.max(.045,1-f),.05)
  })
  cam.up.set(0,0,1);cam.position.set(dist*Math.cos(tilt)*Math.cos(yaw),dist*Math.cos(tilt)*Math.sin(yaw),focus+dist*Math.sin(tilt));cam.lookAt(0,0,focus)
  gl.render(scene,cam)
  if(t-prev>=1000){$('fps').textContent=Math.round(fps*1000/(t-prev))+' fps';prev=t;fps=0}
  fps++
 }
 render=receive;requestAnimationFrame(animate)
}
let bottle=false,track=[]
function heat(r){
 const c=$('heat').getContext('2d'),w=700,h=200
 c.fillStyle='#101e30';c.fillRect(0,0,w,h)
 c.strokeStyle='#25425a';c.lineWidth=1
 for(let x=0;x<w;x+=35){c.beginPath();c.moveTo(x,0);c.lineTo(x,h);c.stroke()}
 for(let y=0;y<h;y+=25){c.beginPath();c.moveTo(0,y);c.lineTo(w,y);c.stroke()}
 if(!sim){
  let t=r.tel,v=Math.max(0,Math.min(1,t.ci/1000||0))
  if(t.cal&&t.sok&&r.mode!=='disconnected'){
   c.fillStyle='hsl('+Math.round(170-165*v)+',80%,'+(18+35*v)+'%)';c.fillRect(95,40,510,120)
   c.fillStyle='white';c.font='bold 31px system-ui';c.fillText('Single pad   '+Math.round(v*100)+'% of span',138,113)
  }
  return
 }
 // Unwrap the actual contact points in the object's local frame.
 let [x,y,z,...m]=r.pose[objIndex]
 for(let [a,b,d,f] of r.spots){
  a-=x;b-=y;d-=z
  let u=a*m[0]+b*m[3]+d*m[6],v=a*m[1]+b*m[4]+d*m[7],s=a*m[2]+b*m[5]+d*m[8]
  let px=w*(.5+Math.atan2(v,u)/(2*Math.PI)),py=h*(.5-s/(bottle?.028:.060))
  if(f<.001)continue
  for(let i of [-w,0,w]){
   let l=px+i,g=c.createRadialGradient(l,py,0,l,py,53)
   g.addColorStop(0,f>1?'#ff6348':f>.4?'#ffd261':'#6cf4db');g.addColorStop(.53,'#16c0b28a');g.addColorStop(1,'#11aaff00')
   c.globalAlpha=Math.min(1,Math.sqrt(f));c.fillStyle=g;c.fillRect(l-54,py-54,108,108)
  }
 }
 c.globalAlpha=1
 $('loads').textContent=r.forces.map((f,i)=>['Pad ','A ','B '][i]+f.toFixed(2)+' N').join('    ·    ')
 if(bottle){
  $('capdata').textContent=r.phase+'   /   '+Math.max(0,r.turn).toFixed(1)+'°   /   Stroke '+r.stroke+' of 9'
  if(!track.length||r.time<track.at(-1)[0])track=[]
  if(!track.length||r.time>track.at(-1)[0]+.04&&r.time<=32)track.push([r.time,r.turn])
  const a=$('turnplot').getContext('2d')
  a.fillStyle='#101e30';a.fillRect(0,0,680,160)
  a.strokeStyle='#32465e';a.lineWidth=1
  for(let i=1;i<9;i++){a.beginPath();a.moveTo(21.25*(1+3.3*i),0);a.lineTo(21.25*(1+3.3*i),160);a.stroke()}
  a.strokeStyle='#ffbf66';a.lineWidth=3;a.beginPath();for(const [t,d] of track)a.lineTo(t*21.25,153-d*.398);a.stroke()
  $('label').textContent='48 MM CAP    /    25 G    /    SIMULATION  '+r.speed+'×'
  $('progress').value=Math.max(0,r.turn)
 }
}
let objIndex
function sliders(){
 $('gv').textContent=percent($('g').value/1000);$('zv').textContent=$('z').value+' mm';$('wv').textContent=$('rotate').checked?(sim?(+$('w').value*.0573).toFixed(1)+'°':String(500+(+$('w').value))):'Locked'
}
function manual(cam=false){
 if(bottle&&!cam){cancelInput();fixtureRun=false}
 sliders();if(!sim)return;
 follow=cam;
 return send('manual',{g:$('g').value/1000,z:$('z').value/120,w:$('w').value/1000,limit:$('limit').checked,rotate:$('rotate').checked,cam,...(bottle&&cam?{token:ticket,assist:$('assist').checked}:{})})
}
function halt(){if(bottle)cancelInput();follow=held=false;return send('STOP')}
$('stop').onclick=halt;
onkeydown=e=>{if(e.code==='Space'){e.preventDefault();halt()}}
onblur=()=>{if(held||follow)halt()}
document.onvisibilitychange=()=>{if(document.hidden&&(follow||held))halt()}
$('view').onclick=()=>{$('eng').hidden=!$('eng').hidden;$('view').textContent=$('eng').hidden?'Engineering':'Demo'}
for(let b of document.querySelectorAll('[data-a]'))b.onclick=()=>{if(bottle){cancelInput();fixtureRun=false;drawPreview(null)}follow=held=false;if(sim){$('g').value=$('z').value=$('w').value=0;$('rotate').checked=false;$('w').disabled=true;$('limit').checked=bottle||b.dataset.a==='limited';sliders()}send(b.dataset.a)}
for(let [id,slider,value] of [['close','g',1000],['open','g',0],['down','z',120],['up','z',0]])$(id).onclick=()=>{$(slider).value=value;manual()}
for(let id of ['g','z','w','limit'])$(id).oninput=()=>manual()
$('rotate').onchange=()=>{$('w').disabled=!$('rotate').checked;$('w').value=0;manual()}
$('arm').onclick=()=>{if(confirm('Grasp open, wrist centred, ranges verified, area clear? ARM energizes enabled channels.'))send('ARM',{confirm:true})}
$('hold').onpointerdown=async e=>{e.currentTarget.setPointerCapture(e.pointerId);held=true;pending=true;if(!await send('begin'))held=false;pending=false}
$('hold').onlostpointercapture=()=>{if(held)halt()}
setInterval(async()=>{if(!held||pending)return;pending=true;await send('move',{g:+$('g').value,w:$('rotate').checked?500+Number($('w').value):latest.tel.cm_w});pending=false},55)
function display(r){
 heat(r);latest=r
 let t=r.tel||{},a=sim?r.request:t.rq_g/1000,b=sim?r.cmd:t.cm_g/1000;
 $('status').textContent=r.mode.toUpperCase()+'  /  '+(sim?(r.lost?'TRACKING LOST':r.auto?'SCRIPTED':follow?'FOLLOW':'MANUAL'):(t.st||'WAIT'))
 $('rq').textContent=Number.isFinite(a)?percent(a):'—';$('cmd').textContent=Number.isFinite(b)?percent(b):'—'
 $('val').innerHTML=sim?'Pad travel<strong>'+r.pad.toFixed(3)+' mm</strong>':'Filtered counts<strong>'+Number(t.flt||0)+'</strong>'
 $('contact').innerHTML='Limit<strong>'+((sim?r.limited:t.lim)?'Latched':'—')+'</strong>'
 if(sim){
  if(bottle)panel(r)
  if(r.lost&&follow){follow=false;if(bottle)cancelInput()}
  if(r.auto&&!follow){
   $('limit').checked=r.limit;$('rotate').checked=r.rotate;$('w').disabled=!r.rotate
   $('g').value=Math.round(r.request*1000);$('z').value=Math.round(r.descent);$('w').value=Math.round(r.wrist/.057296);sliders()
  }
  render(r);if(!bottle)$('read').textContent='Rise '+r.rise.toFixed(1)+' mm   /   Wrist '+r.wrist.toFixed(1)+'°'
  $('feedback').textContent='Simulated contact · '+r.forces.map(v=>v.toFixed(2)).join(' / ')+' N · '+(r.table?'On table':'Off table')
 }else{
  $('arm').disabled=!r.allow||!t.cal||!!t.arm||r.mode==='disconnected';$('hold').disabled=!r.armed||!t.arm||r.mode==='disconnected'
  document.querySelector('[data-a="RELEASE"]').disabled=!r.allow||!t.arm||r.mode==='disconnected'
  $('w').min=(r.cfg.w_lo??0)-500;$('w').max=(r.cfg.w_hi??1000)-500
  $('rotate').disabled=!r.wristOK;$('g').max=r.cfg.g_max||1000
  $('feedback').textContent='Stop '+(t.stop||'—')+' · Fault '+(t.flt_r||'—')+' · '+(r.allow?'Operator gate':'Monitor & calibration only')
  $('read').textContent=r.msg;$('label').textContent='USB / '+r.mode+' · camera commands isolated'
 }
 const {pose,spots,...report}=r;if(!$('eng').hidden)$('diag').textContent=JSON.stringify(report,null,2)
 let row=sim?{s:r.time,mm:r.pad,threshold:.2,request:a,command:b,height:r.rise,wrist:r.wrist,turn:r.turn||0,slip:Number(r.sliding||0),tangent_mm_s:r.tangent_mm_s||0,threadReleased:Number(r.free||0),f0:r.forces[0],f1:r.forces[1],f2:r.forces[2]}:{s:t.us/1e6,counts:t.flt,threshold:t.base+Math.sign(t.ci*t.d||1)*t.thr,raw:t.raw,delta:t.d,ci:t.ci,request:a,command:b,arm:t.arm,limit:t.lim}
 if(hist.length&&row.s<hist.at(-1).s)hist=[]
 if(!Number.isFinite(row.s)||row.s===hist.at(-1)?.s)return
 hist.push(row);if(hist.length>15000)hist.shift()
 let rows=hist.slice(-240),k=sim?'mm':'counts',ys=rows.flatMap(x=>[x[k],x.threshold]).filter(Number.isFinite),lo=sim?-.05:Math.min(...ys)-5,hi=sim?.42:Math.max(...ys)+5
 let c=$('plot').getContext('2d');c.clearRect(0,0,950,160)
 for(let q of ['threshold',k]){
  c.beginPath();c.strokeStyle=q===k?'#68e3c1':'#ffb969';c.lineWidth=3;c.setLineDash(q===k?[]:[9,6]);rows.forEach((x,i)=>c.lineTo(3.95*(240-rows.length+i),155-150*(x[q]-lo)/(hi-lo)));c.stroke()
 }
}
$('csv').onclick=()=>{if(!hist.length)return;let a=document.createElement('a');a.download='unigrip-'+latest.mode+'.csv';a.href=URL.createObjectURL(new Blob([[Object.keys(hist[0]),...hist.map(x=>Object.values(x).map(y=>Number(y)))].join('\n')]));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500)}
async function main(){
 const init=await(await fetch('/init')).json();key=init.key;sim=!!init.geoms.length
 bottle=!!init.drag;objIndex=init.geoms.findIndex(g=>g.n==='part')
 async function change(c){held=follow=false;if(await send(c))location.reload()}
 $('bottle').onclick=()=>change('bottle');$('drag').onclick=()=>change(init.drag>.01?'bottle':'resistant');$('back').onclick=()=>change('cylinder')
 $('capnav').hidden=$('capinfo').hidden=!bottle
 if(bottle){
  $('label').textContent='48 MM CAP   /   25 G   /   SIMULATION'
  $('torque').textContent='Thread resistance   /   '+(init.drag*1000)+' mN·m'
  $('drag').textContent=init.drag>.01?'Try loose cap':'Try tight cap'
 }
 if(!sim){$('heatlabel').textContent='Single sensing electrode';$('keyline').textContent='Uniform colour shows normalized counts only. No spatial or force measurement.'}
 for(let n of ['manual','sim','cam','testinfo'])$(n).hidden=!sim
 if(bottle){$('sim').hidden=true;await setupMirror()}
 $('hw').hidden=$('cal').hidden=sim;sliders()
 if(sim)graphics(init.geoms).catch(e=>error('3D unavailable · '+e))
 else{$('scene').style.height='110px';$('note').textContent='Hardware mode · inspect Engineering for configuration and calibration.';$('signal').textContent='Filtered tactile counts';$('legend').textContent='Filtered counts and estimated threshold line · see raw and signed delta in diagnostics';$('eng').hidden=false}
 setInterval(async()=>{if(busy)return;busy=true;try{display(await(await fetch('/state',{signal:AbortSignal.timeout(600)})).json())}catch(e){held=follow=false;$('status').textContent='DISCONNECTED';error(String(e))}finally{busy=false}},25)
}
main().catch(e=>error(String(e)))
const video=document.querySelector('video'),msg=t=>$('message').textContent=t;
function metrics(p){
 let mean=i=>[0,5,9,13,17].reduce((s,j)=>s+p[j][i],0)/5
 let x=mean(0),y=mean(1),w=Math.max(.01,Math.hypot(p[5][0]-p[17][0],p[5][1]-p[17][1]))
 return [y,[8,12,16,20].reduce((s,j)=>s+Math.hypot(p[j][0]-x,p[j][1]-y),0)/(4*w)]
}
function mapped(q,old){
 let clamp=v=>Math.max(0,Math.min(1,v)),raw=[clamp((q[0]-anchor[0]-.015)/.245),clamp(((anchor[1]-q[1])/(anchor[1]-fist[1])-.08)/.82)]
 return raw.map((v,i)=>{let e=v-old[i];if((v===0||v===1)&&Math.abs(e)<.025)return v;return old[i]+(Math.abs(e)<.017?0:e*(Math.abs(e)>.12?.87:.32))})
}
$('enable').onclick=async()=>{
 if(stream){if(bottle)clearBottle();halt();stream.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;$('camera').hidden=true;$('enable').textContent='Start camera';for(let i of ['palm','fist','follow'])$(i).disabled=true;anchor=fist=null;msg('Camera off');return}
 try{
  $('enable').disabled=true;msg('Loading local model…')
  if(bottle){clearBottle();fixtureRun=false;$('preview').hidden=true}
  if(!tracker)tracker=await createTracker()
  stream=await navigator.mediaDevices.getUserMedia({video:{width:640,height:480}});video.srcObject=stream;await video.play()
  $('camera').hidden=false;$('enable').textContent='Camera off';cameraLoop()
 }catch(e){if(bottle)$('preview').hidden=false;msg('Camera unavailable · '+e.name+' · manual controls remain active')}finally{$('enable').disabled=false}
}
let cameraBusy=false
async function createTracker(){
 let worker
 try{
  if(!window.OffscreenCanvas)throw Error('Canvas support')
  worker=new Worker('/camera-worker.js')
  const call=(data,list=[],timeout=2000)=>new Promise((ok,bad)=>{
    let timer=setTimeout(()=>bad(Error('Tracking timeout')),timeout)
    worker.onmessage=e=>{clearTimeout(timer);if(e.data.error)bad(Error(e.data.error));else ok(e.data)}
    worker.onerror=e=>{clearTimeout(timer);bad(Error(e.message))}
    worker.postMessage(data,list)
  })
  await call({init:true},[],9000)
  return {worker,detect:async(now)=>{
   const image=await createImageBitmap(video)
   return (await call({image,now},[image])).lm
  }}
 }catch(e){
  worker?.terminate()
  const {HandLandmarker,FilesetResolver}=await import('./vision/vision_bundle.mjs')
  const sync=await HandLandmarker.createFromOptions(await FilesetResolver.forVisionTasks('/vision'),{baseOptions:{modelAssetPath:'/vision/hand.task'},runningMode:'VIDEO',numHands:1})

  return {detect:now=>sync.detectForVideo(video,now).landmarks[0]}
 }
}
async function cameraLoop(){
 if(!stream)return
 setTimeout(()=>requestAnimationFrame(cameraLoop),28)
 if(cameraBusy||video.readyState<2||tick===video.currentTime)return
 tick=video.currentTime;let now=performance.now(),lm,source=stream
 cameraBusy=true
 try{lm=await tracker.detect(now)}
 catch(e){halt();tracker?.worker?.terminate();tracker=null;$('enable').click();msg('Camera paused · restart or use manual controls');return}
 finally{cameraBusy=false}
 if(!stream||stream!==source)return
 if(performance.now()-now>200){if(follow)halt();msg('Tracking delayed · reacquire');return}
 let cv=$('bones');cv.width=video.videoWidth;cv.height=video.videoHeight;let ctx=cv.getContext('2d')
 if(bottle){observe(cv,ctx,now);mirrorFrame(lm,now,cv,ctx);return}
 if(!lm){if(now-stamp>220&&follow)halt();$('follow').disabled=true;msg('Show one hand · motion pauses on loss');return}
 stamp=now;points=metrics(lm.map(p=>[p.x*cv.width/cv.height,p.y]))
 ctx.fillStyle='#6fffd4';for(let p of lm){ctx.beginPath();ctx.arc(p.x*cv.width,p.y*cv.height,4,0,7);ctx.fill()}
 $('palm').disabled=false;$('fist').disabled=!anchor;$('follow').disabled=!fist||points[1]<anchor[1]-.15
 msg(follow?'Following vertically · Stop to pause':!anchor?'Capture open palm high in frame':!fist?'Close hand and capture fist':'Reopen hand, then press Follow')
 if(follow&&!pending){
  let v=mapped(points,[$('z').value/120,$('g').value/1000]);$('z').value=Math.round(v[0]*120);$('g').value=Math.round(v[1]*1000)
  pending=true;manual(true).finally(()=>pending=false)
 }
}
$('palm').onclick=()=>{if(performance.now()-stamp<200){halt();anchor=points;fist=null}}
$('fist').onclick=()=>{if(performance.now()-stamp<200&&anchor&&points[1]<anchor[1]-.25)fist=points}
$('follow').onclick=async()=>{if(performance.now()-stamp<200&&fist&&points[1]>=anchor[1]-.15){
   if(!await send('STOP'))return
   $('z').value=$('g').value=0
   $('rotate').checked=false;$('w').disabled=true
   follow=await manual(false)
 }}
