"""Sensor-only controller. No command fields are copied from HTTP to the wire."""
from collections import deque
from statistics import median
import queue
import secrets
import time


class Lease:
    """A fresh operation needs the current epoch. Only heartbeats renew it."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.epoch = secrets.token_hex(12)
        self.owner = None
        self.deadline = 0
        self.last = self.beat = -1

    def expired(self, now):
        return self.owner is not None and now >= self.deadline

    def check(self, a, now):
        client, seq = a.get('client'), a.get('serial')
        if (self.expired(now) or self.epoch != a.get('epoch')
                or not isinstance(client, str) or len(client) != 36
                or type(seq) is not int or self.owner not in (None, client)):
            raise ValueError('Session paused. Start again.')
        if a['c'] == 'heartbeat':
            if not self.owner or seq <= self.beat:
                raise ValueError('Expired heartbeat')
            self.beat = seq
            self.deadline = now + .23
            return
        if seq <= self.last:
            raise ValueError('Old command')
        if self.owner is None:
            if a.get('cam') or a.get('resume') is not True:
                raise ValueError('Press Follow or start a new operation')
            self.owner = client
            self.deadline = now + .23
        self.last = seq


class Pad:
    allowed = frozenset(('HELLO','DISARM','CAL_START','CAL_ABORT','CAL_REST',
                         'CAL_PRESS','CAL_PRESS_END','CAL_ACCEPT'))
    def __init__(self, link, simulated=False):
        self.link = link
        self.simulated = simulated
        self.events = deque(maxlen=10)
        self.identity = False
        self.last = -1e6
        self.us = -1
        self.tel = {}
        self.phase = 'connecting'
        self.prompt = 'Waiting for board identity'
        self.cal = self.pending = self.candidate = None
        self.deadline = 0
        self.generation = 0
        self.window = deque(maxlen=12)
        self.latch = None
        self.pressed = False
        self.tx('HELLO')

    def tx(self, c):
        if c not in self.allowed:
            raise ValueError('Sensor-only transport')
        return self.link.send(c)

    def note(self, s):
        self.prompt = s
        self.events.append([round(time.time(),3),s])

    def clear(self, reason):
        self.generation += 1
        self.pending = self.candidate = self.cal = self.latch = None
        self.deadline = 0
        self.window.clear()
        self.phase = 'paused'
        self.note(reason)

    def stop(self):
        if self.phase not in ('ready','idle','paused','connecting'):
            self.clear('Cancelled · release pad and calibrate again')
            if self.identity:
                self.tx('CAL_ABORT')
        if self.simulated and self.pressed:
            self.press(False)

    def press(self, down):
        if not self.simulated or getattr(self.link,'sim',None) is None:
            raise ValueError('Synthetic input disabled')
        self.link.raw('#press 400' if down else '#press 0')
        self.pressed = down

    def fresh(self, now):
        return self.identity and 0 <= now-self.last < .22

    def request(self, c, now):
        self.pending = (c,self.tx(c))
        self.deadline = now + 1.25
        self.phase = 'ack'

    def start(self, now):
        if not self.fresh(now) or self.tel.get('arm')!=0:
            raise ValueError('Waiting for healthy disarmed telemetry')
        self.clear('Hands off · checking disarm')
        if self.simulated:
            self.press(False)
        self.index = 0
        self.peaks = []
        self.request('DISARM', now)

    def enter(self, phase, now, seconds, hint):
        self.phase = phase
        self.window.clear()
        self.deadline = now + seconds if seconds else 0
        self.note(hint)

    def ack(self,x,t):
        if not self.pending or (x.get('c'),x.get('seq')) != self.pending:
            return
        c, _ = self.pending
        self.pending = None
        if x.get('ok') != 1:
            return self.clear('Rejected · '+str(x.get('err','retry')))
        if c=='DISARM':
            self.request('CAL_ABORT',t)
        elif c=='CAL_ABORT':
            self.enter('confirm',t,2,'Confirming disarm')
        elif c=='CAL_START':
            self.enter('quiet',t,10,'Hands off · waiting for stable rest')
        elif c=='CAL_REST':
            self.enter('rest',t,4,'Keep the pad free · measuring noise')
        elif c=='CAL_PRESS':
            self.enter('capture',t,2.5,'Hold steady · '+str(self.index+1)+'/3')
        elif c=='CAL_PRESS_END':
            self.enter('cap',t,1,'Validating press')
        elif c=='CAL_ACCEPT':
            self.enter('accept',t,1,'Checking thresholds')

    def result(self,x,t):
        if x.get('ph')!=self.phase or self.phase not in ('rest','cap','accept'):
            return
        if x.get('ok')!=1:
            return self.clear('Calibration rejected · retry')
        if self.phase=='rest':
            self.base = x['base']
            if not 0<self.base<100000 or not 0<=x['dev']<self.base*.018:
                return self.clear('Unstable rest · release fully')
            self.noise = max(8,x['dev']*3)
            self.floor = max(45,self.base*.004,4*self.noise)
            self.next_press(t)
        elif self.phase=='cap':
            amp=x['plat']
            if (x['idx']!=self.index or amp < self.floor or x['peak']<amp
                or (self.peaks and not .6 < amp/median(self.peaks) < 1.65)):
                return self.clear('Inconsistent press · retry at the same depth')
            self.peaks.append(amp)
            self.enter('release',t,12,'Release fully · '+str(self.index+1)+'/3')
            if self.simulated:
                self.press(False)
        else:
            if not (x['sign']==1 and x['base']==self.base and
                    0<x['rel']<x['thr']<=min(self.peaks) and x['span']==median(self.peaks)):
                return self.clear('Invalid direction or span · retry')
            self.candidate = {k:x[k] for k in ['base','sign','span','thr','rel']}
            self.enter('verify',t,1,'Waiting for fresh cal=1')

    def next_press(self,t):
        self.enter('press',t,16,'Press and hold · '+str(self.index+1)+'/3')
        if self.simulated:
            self.press(True)

    def sample(self,x,t):
        if not self.identity:
            return
        if not all(type(x.get(k)) is int for k in ('us','raw','flt','arm','act','cal','sok','endstop','base','thr')):
            self.last=-1e6
            return self.clear('Malformed telemetry · reconnect')
        if x['us']<=self.us:
            if x['us']<self.us:
                self.identity=False
                self.clear('Clock reset · restart the connection')
            return
        if t-self.last >= .22 and self.last>0:
            self.clear('Telemetry interrupted · recalibrate')
        self.us=x['us']
        self.tel=x
        if (x['st'] not in ('DISARMED','CALIBRATING') or x['arm']!=0 or x['act']!=0
            or x['sok']!=1 or x['flt_r']!='NONE' or x.get('endstop')!=0
            or not (0<x['raw']<100000 and 0<x['flt']<100000)):
            self.last=-1e6
            if self.phase!='paused':
                self.clear('Unsafe state or invalid reading · release and retry')
            return
        self.last=t
        if self.phase=='connecting':
            self.enter('idle',t,0,'Ready for guided calibration')
        if self.phase=='confirm' and x['st']=='DISARMED' and not x['cal']:
            return self.request('CAL_START',t)
        if self.phase in ('verify','ready'):
            k=self.candidate or self.cal
            if x['st']!='DISARMED' or x['cal']!=1 or x['base']!=k['base'] or x['thr']!=k['thr']:
                return self.clear('Calibration changed · retry')
            if self.phase=='verify':
                self.cal,self.candidate=self.candidate,None
                self.enter('ready',t,0,'Calibrated · try Slow close')
            return
        self.window.append((t,x['flt']))
        values=[v for _,v in self.window]
        if self.phase=='quiet' and len(values)>=9:
            if max(values)-min(values) < max(25,median(values)*.01):
                self.request('CAL_REST',t)
        if self.phase not in ('press','capture','release'):
            return
        delta=x['flt']-self.base
        if delta < -self.floor or delta > self.base*1.8:
            return self.clear('Reversed or saturated · check the plate gap')
        if self.phase=='press' and delta>=self.floor:
            self.request('CAL_PRESS',t)
        elif self.phase=='capture' and len(values)>=7:
            tail=values[-7:]
            if (t-self.window[0][0]>=.36 and min(tail)-self.base>=self.floor
                    and max(tail)-min(tail)<max(self.noise*3,.18*delta)):
                self.request('CAL_PRESS_END',t)
        elif self.phase=='release' and len(values)>=5:
            if max(abs(v-self.base) for v in values[-5:])<max(self.noise*2,.15*self.peaks[-1]):
                self.index+=1
                if self.index==3:
                    self.request('CAL_ACCEPT',t)
                else:
                    self.next_press(t)

    def ingest(self,x,t):
        typ=x['t']
        if typ=='hello':
            self.clear('Checking board')
            self.us=-1
            self.last=-1e6
            self.tel={}
            self.identity=all(x.get(k)==v for k,v in dict(dev='trisense',fw='0.2.0',
                proto=1,touch_gpio=13,grasp_gpio=9,wrist_gpio=10).items())
            if self.identity:
                self.phase='connecting'
                self.tx('DISARM')
            else:
                self.note('Identity mismatch')
        elif typ=='ack':
            self.ack(x,t)
        elif typ=='cal':
            self.result(x,t)
        elif typ=='tel':
            self.sample(x,t)

    def poll(self,now):
        if self.deadline and now>=self.deadline:
            self.clear('Timed out · release and try calibration again')
        if self.last>0 and now-self.last>=.22:
            self.last=-1e6
            self.clear('Link stale · recalibration required')
        for _ in range(64):
            try:
                x=self.link.q.get_nowait()
            except queue.Empty:
                break
            if not isinstance(x,dict):
                self.clear('Malformed record · retry')
                continue
            stamp=x.get('_rx',now)
            if now-stamp>.21:
                self.clear('Input delayed · recalibrate')
                continue
            try:
                self.ingest(x,stamp)
            except (KeyError,TypeError,ValueError,ArithmeticError):
                self.clear('Malformed sample · retry')

    def guard(self,now,cmd,request):
        if not self.fresh(now) or not self.cal:
            raise ValueError('Calibrate the pad first')
        k=self.cal
        d=(self.tel['flt']-k['base'])*k['sign']
        if self.latch is None and d>=k['thr']:
            self.latch=cmd
            self.note('Virtual stop · open and release pad')
        if self.latch is not None:
            self.latch=min(cmd,self.latch)
            if d<=k['rel'] and request<=.001 and cmd<=.001:
                self.latch=None
                self.note('Released · ready')
        return self.latch

    def status(self,now):
        return dict(source='C simulator · virtual stop' if self.simulated else 'Live PCB · virtual stop',
            synthetic=self.simulated,pressed=self.pressed,phase=self.phase,prompt=self.prompt,cal=self.cal,
            healthy=self.fresh(now),tel=self.tel,latched=self.latch is not None,events=list(self.events))
