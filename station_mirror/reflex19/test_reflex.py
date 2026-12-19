"""Run without a serial device. Fake transport records all writes."""
import queue
import unittest
from reflex import Pad
from studio import Lab

HELLO = dict(t='hello',dev='trisense',fw='0.2.0',proto=1,touch_gpio=13,grasp_gpio=9,wrist_gpio=10)
CAL = dict(base=30000,span=400,sign=1,thr=200,rel=100)
TEL = dict(t='tel',us=10,st='DISARMED',arm=0,act=0,sok=1,flt_r='NONE',
           endstop=0,raw=30000,flt=30000,base=30000,cal=0,thr=200)

class Wire:
    def __init__(self):
        self.q=queue.Queue()
        self.writes=[]
    def send(self,c):
        self.writes.append(c)
        return len(self.writes)
    def raw(self,x):
        raise AssertionError(x)

class Guards(unittest.TestCase):
    def setUp(self):
        self.wire=Wire()
        self.p=Pad(self.wire)
        self.p.ingest(HELLO,1)
        self.p.ingest(TEL,1)
        self.lab=Lab()
        self.lab.pad=self.p
        self.first=dict(client='a'*36,epoch=self.lab.lease.epoch,serial=1,resume=True,c='slow')
    def tearDown(self):
        self.assertTrue(set(self.wire.writes)<=set('HELLO DISARM CAL_START CAL_ABORT CAL_REST CAL_PRESS CAL_PRESS_END CAL_ACCEPT'.split()))
    def verified(self):
        p=self.p
        p.phase='accept'
        p.base=30000
        p.peaks=[398,400,405]
        p.result(dict(ph='accept',ok=1,**CAL),1.01)
        self.assertIsNone(p.cal)
        p.ingest(dict(TEL,cal=1,us=11),1.02)
        self.assertEqual(p.cal,CAL)
    def test_latch_hysteresis(self):
        self.verified()
        p=self.p
        for i,(d,cmd,req,expected) in enumerate([(202,.4,.8,.4),(150,.6,.8,.4),(80,.4,.9,.4),(160,0,0,0),(80,0,0,None)]):
            p.ingest(dict(TEL,cal=1,us=12+i,flt=30000+d),1.03)
            self.assertEqual(p.guard(1.04,cmd,req),expected)
    def test_failed_ack_and_duplicate(self):
        p=self.p
        p.start(1)
        c,s=p.pending
        p.ack(dict(c=c,seq=s-1,ok=1),1.01)
        self.assertEqual(p.pending,(c,s))
        p.ack(dict(c=c,seq=s,ok=0),1.02)
        p.ack(dict(c=c,seq=s,ok=1),1.03)
        self.assertEqual(p.phase,'paused')
        self.assertIsNone(p.cal)
    def test_expired_confirmation(self):
        p=self.p
        p.phase='accept'
        p.peaks=[400]*3
        p.base=30000
        p.result(dict(ph='accept',ok=1,**CAL),1.03)
        p.poll(1.28)
        p.ingest(dict(TEL,cal=1,us=22),1.29)
        self.assertIsNone(p.cal)
    def test_wrong_polarity_and_inconsistent(self):
        p=self.p
        p.phase='accept'
        p.peaks=[400]*3
        p.base=30000
        p.result(dict(CAL,ph='accept',ok=1,sign=-1),1)
        self.assertEqual(p.phase,'paused')
        p.phase='cap'
        p.index=1
        p.floor=90
        p.result(dict(ph='cap',idx=1,plat=970,peak=977,ok=1),1)
        self.assertEqual(p.phase,'paused')
    def test_noisy_rest_and_saturation(self):
        p=self.p
        p.phase='rest'
        p.result(dict(ph='rest',base=30000,dev=1400,ok=1),1)
        self.assertEqual(p.phase,'paused')
        self.verified()
        p.ingest(dict(TEL,us=15,raw=100000),1.04)
        self.assertIsNone(p.cal)
    def test_reset_and_reconnect(self):
        self.verified()
        self.p.ingest(dict(TEL,us=1),1.03)
        self.assertFalse(self.p.identity)
        self.p.ingest(HELLO,1.04)
        self.assertIsNone(self.p.cal)
        self.assertFalse(self.p.fresh(1.05))
    def test_transport(self):
        self.verified()
        for i,c in enumerate(['ARM','SET','BENCH','SAVE','DISARM\nARM','hw_ARM','hw_SET','press_pad','tactile_off',None]):
            with self.assertRaises((ValueError,TypeError)):
                self.p.tx(c)
            with self.assertRaises((ValueError,TypeError)):
                self.lab.dispatch(dict(self.first,c=c,serial=10+i),1.03)
        self.lab.dispatch(dict(self.first,c='bottle',serial=80),1.04)
        self.assertFalse(self.lab.slow)
        self.lab.dispatch({'c':'hw_DISARM'},1.06)
        self.assertEqual(self.wire.writes,['HELLO','DISARM','DISARM'])
    def test_stalled_link(self):
        self.verified()
        self.lab.dispatch(self.first,1.03)
        self.lab.dispatch(dict(self.first,c='heartbeat',serial=2),1.15)
        self.lab.supervise(1.25)
        self.assertTrue(self.lab.frozen)
        self.assertIsNone(self.p.cal)
        self.assertIsNone(self.lab.lease.owner)
    def test_missing_heartbeat(self):
        l=self.lab
        l.pad=None
        l.dispatch(self.first,1)
        for _ in range(3):
            l.status()
        l.supervise(1.231)
        self.assertTrue(l.frozen)
        self.assertIsNone(l.lease.owner)
        l.dispatch(dict(self.first,c='heartbeat',serial=2),1.24)
        for msg in [self.first,dict(self.first,epoch=l.lease.epoch,resume=False)]:
            with self.assertRaises(ValueError):
                l.dispatch(msg,1.25)
        l.dispatch(dict(self.first,epoch=l.lease.epoch),1.26)
        self.assertTrue(l.slow)
    def test_stop_invalidates_camera_and_duplicate(self):
        l=self.lab
        l.pad=None
        l.dispatch(self.first,1)
        with self.assertRaises(ValueError):
            l.dispatch(self.first,1.01)
        l.dispatch(dict(c='hw_STOP'),1.02)
        self.assertFalse(l.slow)
        self.assertIsNone(l.mirror)
        with self.assertRaises(ValueError):
            l.dispatch(dict(self.first,serial=3),1.03)
        with self.assertRaises(ValueError):
            l.dispatch(dict(self.first,cam=True,epoch=l.lease.epoch),1.04)
    def test_timeout_and_wrong_identity(self):
        p=self.p
        p.start(1)
        p.poll(3)
        self.assertIsNone(p.pending)
        p.ingest(dict(HELLO,proto=2),3)
        p.ingest(TEL,3)
        with self.assertRaises(ValueError):
            p.start(3.01)

if __name__=='__main__':
    unittest.main(verbosity=2)
