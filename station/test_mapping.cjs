// Exercise the exact vision functions from Studio using deterministic 21-point inputs.
const assert=require('node:assert'),fs=require('node:fs')
const js=fs.readFileSync(__dirname+'/studio.js','utf8')
const factory=new Function(js.slice(js.indexOf('function metrics('),js.indexOf("$('enable').onclick"))+';let anchor,fist;return {metrics,mapped,cal:(a,b)=>{anchor=a;fist=b}}')
const {metrics,mapped,cal}=factory()
function palm(y,r){
 let p=Array.from({length:21},()=>[.5,y])
 p[5][0]=.43;p[17][0]=.57
 for(let i of [8,12,16,20])p[i][1]=y-r
 return metrics(p)
}
cal(palm(.35,.27),palm(.35,.04))
let v=[0,0],raw=[],filtered=[],rise=[]
for(let i=0;i<120;i++){
 let n=.012*Math.sin(i*2.8),q=palm(.4875+n*.245,.27-.23*(.49+n*.82))
 v=mapped(q,v)
 if(i>=30){raw.push(.5+n);filtered.push(v[1])}
}
function sd(a){let mean=a.reduce((u,w)=>u+w)/a.length;return Math.sqrt(a.reduce((u,w)=>u+(w-mean)**2,0)/a.length)}
console.log('Synthetic 30 Hz input. Closure SD before / after (fraction of full range)',sd(raw),sd(filtered))
assert(sd(filtered)<sd(raw))
v=[0,0]
for(let i=0;i<60;i++){v=mapped(palm(.62,.04),v);rise.push(v[1])}
console.log('Frames until mapped 90%',1+rise.findIndex(x=>x>=.9),'vertical, grasp',v)
assert(v[0]>.95&&v[1]>.95)
for(let i=0;i<20;i++)v=mapped(palm(.35,.27),v)
assert(Math.max(...v)<.03)
