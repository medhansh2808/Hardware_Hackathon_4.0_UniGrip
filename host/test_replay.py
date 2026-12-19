"""Mutate real simulator output and verify the report refuses bad cycles."""
import json
from pathlib import Path
import subprocess
import sys
from reflex_report import validate

if __name__=='__main__':
    log=subprocess.check_output([sys.executable,str(Path(__file__).with_name('check_sim.py'))],text=True)
    print('Good cycle',validate(log))
    for pattern,key,value in [
        ({'t':'hello'},'idf','unverified'),
        ({'ph':'accept'},'ok',0),
        ({'c':'ARM'},'ok',0),
        ({'e':'LIMIT'},'comp',0),
        ({'stop':'COMMS'},'cm_g',0),
        ({'stop':'COMMS'},'lim',0),
        ({'stop':'COMMS'},'stop','NONE'),
        ({'c':'RELEASE'},'ok',0),
        ({'st':'DISARMED','t':'tel'},'arm',1)]:
        rows=[json.loads(x) for x in log.splitlines()[:-1]]
        hit=next(x for x in rows if pattern.items()<=x.items())
        hit[key]=value
        try:
            validate('\n'.join(map(json.dumps,rows))+'\nPASS simulation only')
        except ValueError:
            print('Rejected',pattern,key,value)
        else:
            raise AssertionError(pattern)
