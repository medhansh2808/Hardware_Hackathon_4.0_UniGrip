const $=s=>document.getElementById(s),T=THREE,log=s=>{$('log').textContent=new Date().toLocaleTimeString()+'  '+s+'\n'+$('log').textContent.slice(0,1500)};
let tel={},mode='idle',desired=0,prev='',hist=[],parts=[],tracking=false,cam=false,seen=0,queue=[],active=false;
function set(v){desired=Math.round(v);$('target').value=desired;$('req').textContent=desired+'%'}
function action(c){tracking=false;mode='idle';queue=[c];if(c!=='hold')set(0)}
function move(v){if(!tel.ready)return;if(mode!=='move'){queue.push('start');mode='move'}set(v)}
function knobs(){$('ct').textContent=$('contact').value+'%';$('tt').textContent=$('thr').value+'% span'}
knobs();$('contact').oninput=$('thr').oninput=knobs;
$('reset').onclick=()=>{action('reset');tel={};hist=[];log('Recalibrating')};
$('close').onclick=()=>{tracking=false;move(100)};
$('target').oninput=e=>{tracking=false;move(+e.target.value)};
for(const k of ['hold','release','halt'])$(k).onclick=()=>action(k);
onkeydown=e=>{if(e.code==='Space'){e.preventDefault();action('halt')}};
$('drop').onclick=()=>{tracking=false;mode='idle';queue=[];log('SET paused · watch for COMMS')};
$('manual').onclick=()=>action('hold');
document.onvisibilitychange=()=>{if(document.hidden)action('hold')};
function show(r){
 tel=r;let st=r.st||'STARTING';$('badge').textContent=st.replaceAll('_',' ');
 for(let k of ['close','target','hold','release','drop'])$(k).disabled=!r.ready;
 $('gr').textContent=(r.cm_g||0)/10+'%';$('delta').textContent=r.d??'—';$('limit').textContent=r.thr||'—';
 $('why').textContent=r.error||(!r.ready?(r.st==='DISARMED'?'Stopped. Apply & recalibrate to restart.':'Calibrating with three simulated presses…'):'Stop reason · '+r.stop+'   /   Raw · '+r.raw);
 let key=st+' / '+(r.stop||'');if(key!==prev){log(key);prev=key}
 if(!r.us||hist.at(-1)?.us===r.us)return;
 hist.push(r);if(hist.length>12000)hist.shift();
 let ctx=$('plot').getContext('2d');ctx.clearRect(0,0,970,180);
 let rows=hist.slice(-200);
 for(let [k,col] of [['thr','#ffbc73'],['d','#61e5bc']]){
 ctx.strokeStyle=col;ctx.lineWidth=3;ctx.setLineDash(k==='thr'?[10,8]:[]);ctx.beginPath();
 rows.forEach((q,i)=>ctx.lineTo((200-rows.length+i)*4.86,160-Math.min(470,Math.max(-40,q[k]||0))*.32));ctx.stroke()}
}
setInterval(async()=>{if(active)return;active=true;
 if(tracking&&performance.now()-seen>500){action('hold');log('Hand lost · hold')}
 let c=queue.shift()||(mode==='move'?'move':'poll');
 try{let res=await fetch('/sim',{method:'POST',headers:{'X-Lab':'1'},body:JSON.stringify({c,g:desired*10,contact:$('contact').value*10,thr:$('thr').value*10}),signal:AbortSignal.timeout(1000)});show(await res.json())}
 catch{mode='idle';tracking=false;$('badge').textContent='OFFLINE · check terminal'}finally{active=false}},55)
$('save').onclick=()=>{let a=document.createElement('a'),keys='us st cm_g raw flt d thr lim stop'.split(' ');a.href=URL.createObjectURL(new Blob([[keys.join(','),...hist.map(r=>keys.map(k=>r[k]).join(','))].join('\n')]));a.download='UniGrip_sim.csv';a.click()}
async function model(){
const el=$('scene'),gl=new T.WebGLRenderer({antialias:true,alpha:true}),s=new T.Scene(),camera=new T.PerspectiveCamera(34,1,1,2000);
el.append(gl.domElement);gl.setPixelRatio(Math.min(devicePixelRatio,1.6))
let data=await(await fetch('cad.bin')).arrayBuffer(),offset=0;
for(let [n,v,i,x,y,r] of await(await fetch('cad.json')).json()){
 let g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(data,offset,v),3));offset+=4*v;g.setIndex(new T.BufferAttribute(new Uint32Array(data,offset,i),1));offset+=4*i;g.computeVertexNormals()
 let color=/passive|Pad/.test(n)?0x42daba:/pcb/.test(n)?0xffac4f:/C4[12]/.test(n)?0x6598c6:/gear|body/.test(n)?0x8195a7:0xdce6ed;
 let m=new T.Mesh(g,new T.MeshStandardMaterial({color,roughness:.58,metalness:.15,side:T.DoubleSide}));s.add(m);
 parts.push([m,new T.Vector3(...x),new T.Vector3(...y),new T.Quaternion().setFromRotationMatrix(new T.Matrix4().set(...r.slice(0,3),0,...r.slice(3,6),0,...r.slice(6),0,0,0,0,1))])}
s.add(new T.HemisphereLight(0xffffff,0xa1b3cb,1.8));let l=new T.DirectionalLight(0xffffff,2.3);l.position.set(4,6,3);s.add(l);
let focus=new T.Vector3(45,117,-93),yaw=.62,tilt=.46,dist=365,drag=false;
let grid=new T.GridHelper(450,24,0x45596a,0x283c4d);grid.position.set(45,27,-93);s.add(grid)
el.onpointerdown=e=>{drag=true;el.setPointerCapture(e.pointerId)};el.onpointerup=el.onpointercancel=()=>drag=false;
el.onpointermove=e=>{if(drag){yaw-=e.movementX*.01;tilt=Math.max(-1.45,Math.min(1.45,tilt+e.movementY*.01))}};
el.onwheel=e=>{e.preventDefault();dist=Math.min(700,Math.max(160,dist+e.deltaY*.25))}
new ResizeObserver(()=>{gl.setSize(el.clientWidth,el.clientHeight);camera.aspect=el.clientWidth/el.clientHeight;camera.updateProjectionMatrix()}).observe(el)
let last="";function draw(){requestAnimationFrame(draw);let key=[yaw,tilt,dist,el.clientWidth,el.clientHeight,tel.cm_g].join();if(key===last)return;last=key;let t=(tel.cm_g||0)/1000;for(let [m,a,b,q] of parts){m.position.lerpVectors(a,b,t);m.quaternion.identity().slerp(q,t)}
camera.position.setFromSphericalCoords(dist,Math.PI/2-tilt,yaw).add(focus);camera.lookAt(focus);gl.render(s,camera)}draw()}
model().catch(e=>{$('guide').textContent='3D unavailable · enable WebGL';console.error(e)})
let detector,video=document.querySelector('video'),stream,latest=-1;
const msg=s=>$('message').textContent=s;
$('follow').onclick=()=>{if(performance.now()-seen<400){tracking=true;log('Gesture control active')}};
function off(){if(tracking)action('hold');cam=false;stream?.getTracks().forEach(t=>t.stop());video.srcObject=null;$('enable').textContent='Enable camera';$('follow').disabled=true;$('bones').width=1;msg('Camera off · Manual mode')}
$('enable').onclick=async()=>{
 if(cam)return off();
 $('enable').disabled=true;msg('Loading local hand model…');
 try{
 let {HandLandmarker,FilesetResolver}=await import('./vision/vision_bundle.mjs')
 detector??=await HandLandmarker.createFromOptions(await FilesetResolver.forVisionTasks('/vision'),{baseOptions:{modelAssetPath:'/vision/hand.task'},runningMode:'VIDEO',numHands:1});
 stream=await navigator.mediaDevices.getUserMedia({video:{width:640,height:480},audio:false});video.srcObject=stream;await video.play();cam=true;$('enable').textContent='Camera off';frame()
 }catch(e){off();msg(e.name+' · Check camera permission and localhost');console.error(e)}finally{$('enable').disabled=false}}
function frame(){
 if(!cam)return;setTimeout(()=>requestAnimationFrame(frame),50);
 if(video.readyState<2||video.currentTime===latest)return;latest=video.currentTime
 let now=performance.now(),p=detector.detectForVideo(video,now).landmarks[0],c=$('bones'),ctx=c.getContext('2d');c.width=video.videoWidth;c.height=video.videoHeight;
 if(!p){$('follow').disabled=true;msg('Show your palm');return}
 seen=now;let xy=i=>[p[i].x*c.width,p[i].y*c.height],d=(i,j)=>Math.hypot(...xy(i).map((v,k)=>v-xy(j)[k]));
 ctx.strokeStyle='#63ffd5';ctx.lineWidth=4;
 for(let chain of [[0,1,2,3,4],[0,5,6,7,8],[5,9,10,11,12],[9,13,14,15,16],[13,17,18,19,20],[17,0]]){
 ctx.beginPath();chain.forEach(i=>ctx.lineTo(...xy(i)));ctx.stroke()}
 let v=Math.round(100*[5,9,13,17].reduce((a,i)=>a+Math.max(0,Math.min(1,(1.5-d(i+3,0)/Math.max(1,d(i+1,0)))/.65)),0)/4);
 $('follow').disabled=!tel.ready||(!tracking&&v>22);msg((tracking?'Following · ':v>22?'Open palm to start · ':'Press Follow hand · ')+v+'%');
 if(tracking)move(v<12?0:desired*.55+v*.45)
}
