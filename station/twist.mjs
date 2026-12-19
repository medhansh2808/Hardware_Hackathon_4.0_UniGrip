// Simulation input only. Projected palm rotation, not 3-D pronation.
// Unmirrored normalized landmarks. Flip sign via calibration, not CSS.
export class Twist {
  constructor(sign=1){this.sign=sign<0?-1:1;this.stop()}
  stop(){this.last=null;this.time=null;this.w=0}
  sample(p,ms,aspect=4/3){
    const bail=()=>{this.stop();return null}
    if(!p?.[5]||!p[17]||!Number.isFinite(ms)||!(aspect>0))return bail()
    const dx=(p[5].x-p[17].x)*aspect,dy=p[5].y-p[17].y
    if(!Number.isFinite(dx+dy)||Math.hypot(dx,dy)<.045)return bail()
    const a=Math.atan2(dy,dx)
    if(this.last===null){this.last=a;this.time=ms;return 0}
    const dt=(ms-this.time)/1000,da=Math.atan2(Math.sin(a-this.last),Math.cos(a-this.last))
    if(dt<=0||dt>.22||Math.abs(da)>.6)return bail()
    this.time=ms
    if(Math.abs(da)>.012){
      this.last=a
      const delta=Math.max(-2*dt,Math.min(2*dt,this.sign*da))
      this.w=Math.max(-.49,Math.min(.49,this.w+delta))
    }
    return this.w
  }
}
