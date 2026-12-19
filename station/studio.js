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
 const meshes=await (await fetch('/mesh')).json(),el=$('scene'),gl=new T.WebGLRenderer({antialias:true,alpha:true}),scene=new T.Scene(),cam=new T.PerspectiveCamera(36,1,.005,3);
 gl.setPixelRatio(Math.min(devicePixelRatio,1.45));el.append(gl.domElement)
 for(let [i,g] of geoms.entries()){
  if(g.n==='table'||!g.n){parts.push(null);continue}
  let geo=new T.BufferGeometry()
  if(g.mesh>=0){
   let x=meshes[g.mesh];geo.setAttribute('position',new T.Float32BufferAttribute(x.v,3));geo.setIndex(x.f);geo.computeVertexNormals()
  }else{geo=new T.CylinderGeometry(g.size[0],g.size[0],g.size[1]*2,64);geo.rotateX(Math.PI/2)}
  const obj=new T.Mesh(geo,new T.MeshStandardMaterial({color:new T.Color(...g.rgba.slice(0,3)),side:T.DoubleSide,roughness:.58,metalness:.18}));
  obj.matrixAutoUpdate=false;scene.add(obj);parts.push(obj)
 }
 let grid=new T.GridHelper(.64,32,0x5d7891,0x324354);grid.rotation.x=Math.PI/2;scene.add(grid)
 scene.add(new T.AmbientLight(0xffffff,.78));let light=new T.DirectionalLight(0xfff8ec,1.65);light.position.set(.5,-.7,.9);scene.add(light)
 let yaw=-.95,tilt=.26,dist=.51,drag=false;
 el.onpointerdown=e=>{drag=true;el.setPointerCapture(e.pointerId)};el.onpointerup=el.onpointercancel=()=>drag=false
 el.onpointermove=e=>{if(drag){yaw-=e.movementX*.01;tilt=Math.max(.01,Math.min(1.5,tilt+e.movementY*.008))}}
 el.onwheel=e=>{e.preventDefault();dist=Math.max(.18,Math.min(.85,dist+.00045*e.deltaY))}
 new ResizeObserver(()=>{gl.setSize(el.clientWidth,el.clientHeight);cam.aspect=el.clientWidth/el.clientHeight;cam.updateProjectionMatrix()}).observe(el)
 render=r=>{
  for(let [i,obj] of parts.entries())if(obj){let [x,y,z,...a]=r.pose[i];obj.matrix.set(...a.slice(0,3),x,...a.slice(3,6),y,...a.slice(6),z,0,0,0,1);obj.matrixWorldNeedsUpdate=true}
  markers.forEach(x=>x.visible=false)
  r.spots.forEach(([x,y,z,f],i)=>{
   if(!markers[i]){markers[i]=new T.Mesh(new T.SphereGeometry(.0028,12,10),new T.MeshBasicMaterial());scene.add(markers[i])}
   let m=markers[i];m.position.set(x,y,z);m.visible=true;m.material.color.setRGB(1,Math.max(.04,1-f),.04)
  })
  cam.up.set(0,0,1);cam.position.set(dist*Math.cos(tilt)*Math.cos(yaw),dist*Math.cos(tilt)*Math.sin(yaw),.133+dist*Math.sin(tilt));cam.lookAt(0,0,.133);gl.render(scene,cam)
 }
}
function sliders(){
 $('gv').textContent=percent($('g').value/1000);$('zv').textContent=$('z').value+' mm';$('wv').textContent=$('rotate').checked?(sim?(+$('w').value*.0573).toFixed(1)+'°':String(500+(+$('w').value))):'Locked'
}
function manual(cam=false){
 sliders();if(!sim)return;
 follow=cam;
 return send('manual',{g:$('g').value/1000,z:$('z').value/120,w:$('w').value/1000,limit:$('limit').checked,rotate:$('rotate').checked,cam})
}
function halt(){follow=held=false;send('STOP')}
$('stop').onclick=halt;
onkeydown=e=>{if(e.code==='Space'){e.preventDefault();halt()}}
onblur=()=>{if(held||follow)halt()}
document.onvisibilitychange=()=>{if(document.hidden&&(follow||held))halt()}
$('view').onclick=()=>{$('eng').hidden=!$('eng').hidden;$('view').textContent=$('eng').hidden?'Engineering':'Demo'}
for(let b of document.querySelectorAll('[data-a]'))b.onclick=()=>{follow=held=false;if(sim){$('g').value=$('z').value=$('w').value=0;$('rotate').checked=false;$('w').disabled=true;$('limit').checked=b.dataset.a==='limited';sliders()}send(b.dataset.a)}
for(let [id,slider,value] of [['close','g',1000],['open','g',0],['down','z',120],['up','z',0]])$(id).onclick=()=>{$(slider).value=value;manual()}
for(let id of ['g','z','w','limit'])$(id).oninput=()=>manual()
$('rotate').onchange=()=>{$('w').disabled=!$('rotate').checked;$('w').value=0;manual()}
$('arm').onclick=()=>{if(confirm('Grasp open, wrist centred, ranges verified, area clear? ARM energizes enabled channels.'))send('ARM',{confirm:true})}
$('hold').onpointerdown=async e=>{e.currentTarget.setPointerCapture(e.pointerId);held=true;pending=true;if(!await send('begin'))held=false;pending=false}
$('hold').onlostpointercapture=()=>{if(held)halt()}
setInterval(async()=>{if(!held||pending)return;pending=true;await send('move',{g:+$('g').value,w:$('rotate').checked?500+Number($('w').value):latest.tel.cm_w});pending=false},55)
function display(r){
 latest=r
 let t=r.tel||{},a=sim?r.request:t.rq_g/1000,b=sim?r.cmd:t.cm_g/1000;
 $('status').textContent=r.mode.toUpperCase()+'  /  '+(sim?(r.lost?'TRACKING LOST':r.auto?'SCRIPTED':follow?'FOLLOW':'MANUAL'):(t.st||'WAIT'))
 $('rq').textContent=Number.isFinite(a)?percent(a):'—';$('cmd').textContent=Number.isFinite(b)?percent(b):'—'
 $('val').innerHTML=sim?'Pad travel<strong>'+r.pad.toFixed(3)+' mm</strong>':'Filtered counts<strong>'+Number(t.flt||0)+'</strong>'
 $('contact').innerHTML='Limit<strong>'+((sim?r.limited:t.lim)?'Latched':'—')+'</strong>'
 if(sim){
  if(r.lost)follow=false
  if(r.auto){
   $('limit').checked=r.limit;$('rotate').checked=r.rotate;$('w').disabled=!r.rotate
   $('g').value=Math.round(r.request*1000);$('z').value=Math.round(r.descent);$('w').value=Math.round(r.wrist/.057296);sliders()
  }
  render(r);$('read').textContent='Rise '+r.rise.toFixed(1)+' mm   /   Wrist '+r.wrist.toFixed(1)+'°'
  $('feedback').textContent='Simulated contact · '+r.forces.map(v=>v.toFixed(2)).join(' / ')+' N · '+(r.table?'On table':'Off table')
 }else{
  $('arm').disabled=!r.allow||!t.cal||!!t.arm||r.mode==='disconnected';$('hold').disabled=!r.armed||!t.arm||r.mode==='disconnected'
  document.querySelector('[data-a="RELEASE"]').disabled=!r.allow||!t.arm||r.mode==='disconnected'
  $('w').min=(r.cfg.w_lo??0)-500;$('w').max=(r.cfg.w_hi??1000)-500
  $('rotate').disabled=!r.wristOK;$('g').max=r.cfg.g_max||1000
  $('feedback').textContent='Stop '+(t.stop||'—')+' · Fault '+(t.flt_r||'—')+' · '+(r.allow?'Operator gate':'Monitor & calibration only')
  $('read').textContent=r.msg;$('label').textContent='USB / '+r.mode+' · camera commands isolated'
 }
 const {pose,spots,...report}=r;$('diag').textContent=JSON.stringify(report,null,2)
 let row=sim?{s:r.time,mm:r.pad,threshold:.2,request:a,command:b,height:r.rise,wrist:r.wrist,f0:r.forces[0],f1:r.forces[1],f2:r.forces[2]}:{s:t.us/1e6,counts:t.flt,threshold:t.base+Math.sign(t.ci*t.d||1)*t.thr,raw:t.raw,delta:t.d,ci:t.ci,request:a,command:b,arm:t.arm,limit:t.lim}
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
 for(let n of ['manual','sim','cam','testinfo'])$(n).hidden=!sim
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
 if(stream){halt();stream.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;$('camera').hidden=true;$('enable').textContent='Start camera';for(let i of ['palm','fist','follow'])$(i).disabled=true;anchor=fist=null;msg('Camera off');return}
 try{
  $('enable').disabled=true;msg('Loading local model…')
  const {HandLandmarker,FilesetResolver}=await import('./vision/vision_bundle.mjs')
  tracker??=await HandLandmarker.createFromOptions(await FilesetResolver.forVisionTasks('/vision'),{baseOptions:{modelAssetPath:'/vision/hand.task'},runningMode:'VIDEO',numHands:1})
  stream=await navigator.mediaDevices.getUserMedia({video:{width:640,height:480}});video.srcObject=stream;await video.play()
  $('camera').hidden=false;$('enable').textContent='Camera off';cameraLoop()
 }catch(e){msg('Camera unavailable · '+e.name+' · manual controls remain active')}finally{$('enable').disabled=false}
}
function cameraLoop(){
 if(!stream)return
 setTimeout(()=>requestAnimationFrame(cameraLoop),28)
 if(video.readyState<2||tick===video.currentTime)return
 tick=video.currentTime;let now=performance.now(),lm=tracker.detectForVideo(video,now).landmarks[0]
 let cv=$('bones');cv.width=video.videoWidth;cv.height=video.videoHeight;let ctx=cv.getContext('2d')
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
