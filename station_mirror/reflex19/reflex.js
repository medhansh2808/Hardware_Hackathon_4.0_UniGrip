// Closed loop on the virtual hand. No hardware motion commands.
const operatorId=crypto.randomUUID()
let session='',counter=0,active=false,localGeneration=0,pulse=false,stopping=null
async function postFrame(packet,stop=false){
 const r=await fetch('/control',{method:'POST',headers:{'X-Lab':key},
  body:JSON.stringify(packet),keepalive:stop,signal:AbortSignal.timeout(stop?900:650)})
 const answer=await r.json()
 if(!r.ok)throw Error(answer.error||'Refused')
 return answer
}
function pauseClient(){
 active=false;follow=held=false;localGeneration++
 if(bottle)cancelInput()
}
function stopSession(transition=false){
 if(!transition)pauseClient();else{active=false;localGeneration++}
 if(stopping)return stopping
 stopping=postFrame({c:'STOP'},true).then(x=>{session=x.epoch;return true})
 .catch(e=>{error('Stop not confirmed · '+e);return false}).finally(()=>stopping=null)
 return stopping
}
async function send(c,fields={}){
 if(c==='STOP')return stopSession()
 let gen=localGeneration
 if(stopping&&!(await stopping))return false
 if(gen!==localGeneration||document.hidden)return false
 const id=++counter
 if(['reset','calibrate','tactile_on','tactile_off','cylinder','egg','glass','cup','bottle','resistant'].includes(c))active=false
 try{
  const x=await postFrame({...fields,c,client:operatorId,serial:id,epoch:session,resume:!fields.cam})
  if(gen!==localGeneration)return false
  if(x.epoch!==session){
   session=x.epoch
   if(c==='heartbeat'){
    pauseClient()
    if(latest.lost)error('Paused · start a new operation or press Follow')
    return false
   }
   localGeneration++
  }
  active=x.active
  error('');return true
 }catch(e){
  if(gen===localGeneration){
   error(String(e))
   pauseClient()
   await stopSession()
  }
  return false
 }
}
setInterval(async()=>{
 if(!active||pulse||!session)return
 if(document.hidden||!document.hasFocus()){halt();return}
 pulse=true
 try{await send('heartbeat')}finally{pulse=false}
},65)
window.addEventListener('pagehide',()=>{if(active||follow)halt()})
let logs=[],signalRows=[],lastStamp=-1,logTime=0
function initReflex(init){
 session=init.epoch
 $('proof').onclick=()=>{halt();window.open('/reflex.html','_blank','noopener')}
 $('source').textContent=init.sensor?'Checking pad…':sim?'MuJoCo · simulation':'C simulator'
 if(!init.sensor)return
 document.body.classList.add('haspad')
 $('padlab').hidden=false
 $('calbegin').onclick=async()=>{await halt();await send('calibrate')}
 $('gradual').onclick=()=>{follow=false;send('slow')}
 $('ungrip').onclick=()=>{follow=false;$('g').value=0;manual()}
 $('simpress').onclick=()=>send($('simpress').dataset.pressed==='1'?'free_pad':'press_pad')
 $('tactile').disabled=true
 $('padexport').onclick=()=>{
  if(!logs.length)return
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([logs.map(x=>JSON.stringify(x)).join('\n')+'\n'],{type:'application/x-ndjson'}))
  a.download='UniGrip-pad-'+Date.now()+'.jsonl';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
}
function updatePad(r){
 const p=r.source_pad
 if(!p)return
 const t=p.tel,k=p.cal,ok=!!k&&p.healthy
 const req=Math.round(r.request*1000),cmd=Math.round(r.cmd*1000)
 $('source').textContent=p.source
 $('pstate').textContent=(p.healthy?t.st:'NO VALID DATA')+' · '+(p.latched?'LATCHED':r.paused?'PAUSED':p.phase.toUpperCase())
 $('pstate').style.color=p.latched||!p.healthy?'#ffb877':'#71efd1'
 $('guideword').textContent=p.prompt
 $('calbegin').disabled=!p.healthy||!['paused','idle','ready'].includes(p.phase)
 $('gradual').disabled=!ok||bottle||p.latched
 $('ungrip').disabled=!ok||bottle
 $('simpress').hidden=!p.synthetic
 $('simpress').disabled=!ok
 $('simpress').dataset.pressed=p.pressed?'1':'0'
 $('simpress').textContent=p.pressed?'Release pad':'Press pad'
 const d=ok?(t.flt-k.base)*k.sign:0
 $('padcounts').textContent=p.healthy?'Filtered '+t.flt+(ok?'  ·  Δ '+d+'  ·  Trip '+k.thr+'  ·  Release '+k.rel:'')+' counts':'Waiting for a fresh sample'
 $('electrode').style.background=ok?'hsl('+(172-155*Math.max(0,Math.min(d/k.span,1)))+' 80% 52%)':'#506177'
 $('electrode').textContent=ok?Math.max(0,Math.round(d/k.span*100))+'%':'—'
 for(const [id,n] of [['ask',req],['heldcmd',cmd]]){
  $(id).style.width=n/10+'%';$(id+'val').textContent=n
 }
 if(p.healthy&&t.us!==lastStamp){
  if(t.us<lastStamp)signalRows=[]
  lastStamp=t.us;signalRows.push(ok?d:t.flt)
  if(signalRows.length>150)signalRows.shift()
 }
 if(!ok&&signalRows.length&&signalRows[0]!==undefined&&p.phase==='paused')signalRows=[]
 if(ok&&$('padtrace').dataset.valid!=='1')signalRows=[]
 $('padtrace').dataset.valid=ok?'1':'0'
 const c=$('padtrace').getContext('2d')
 c.clearRect(0,0,520,106)
 const max=Math.max(2,...signalRows,k?.span||0),min=ok?Math.min(-10,...signalRows):Math.min(max-20,...signalRows)
 const y=v=>98-88*(v-min)/(max-min)
 if(ok)for(const [v,col] of [[k.thr,'#ffb760'],[k.rel,'#7e9ef5']]){
  c.setLineDash([6,5]);c.strokeStyle=col;c.beginPath();c.moveTo(0,y(v));c.lineTo(520,y(v));c.stroke()
 }
 c.setLineDash([]);c.lineWidth=3;c.strokeStyle='#63e6c8';c.beginPath()
 signalRows.forEach((v,i)=>c.lineTo((150-signalRows.length+i)*3.46,y(v)));c.stroke()
 $('padnotes').textContent=p.events.slice(-4).reverse().map(([ts,v])=>new Date(ts*1000).toLocaleTimeString()+'   '+v).join('\n')
 if(performance.now()-logTime>=40){
  logTime=performance.now()
  logs.push({utc:new Date().toISOString(),source:p.source,device_us:t.us,board_state:t.st,
   fresh:p.healthy,filtered_counts:t.flt,raw_counts:t.raw,delta_counts:ok?d:null,
   trip_counts:k?.thr??null,release_counts:k?.rel??null,request_per_1000:req,command_per_1000:cmd,
   virtual_latch:p.latched,reason:r.reason,calibration:p.phase,fault:t.flt_r,event:p.prompt})
  if(logs.length>24000)logs.shift()
 }
}
