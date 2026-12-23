# SPDX-License-Identifier: GPL-2.0-or-later
"""Exchange saves across the two E1 editions using temporary copies of the measured PEs."""
import argparse,json,shutil,tempfile
from control import *
parser=argparse.ArgumentParser()
parser.add_argument('--first',type=Path,default=ROOT/'output/smallcode/chocolate-e1.exe')
parser.add_argument('--second',type=Path,default=ROOT/'output/smallfile/chocolate-e1.exe')
parser.add_argument('--out',type=Path,default=ROOT/'output/exchange.json')
args=parser.parse_args()
originals=[p.resolve() for p in (args.first,args.second)]
out={'executables':[digest(x.read_bytes()) for x in originals],'saves':[]}
fixtures=json.loads((ROOT/'tests/routes.json').read_text())['routes']
def sample(s):
    # Omit transient message and cumulative sound/MIDI counters.
    return s[:40]+s[42:43]+s[44:48]
def flagged(row,flags):
    f,s,t,b=row
    return f,s,t,b|flags
with tempfile.TemporaryDirectory(dir=ROOT/'proof') as tmp:
    for road,first in [('episode',1),('secret',3)]:
        actions=route(road)
        for ending in fixtures[road]['exits']:
            level=ending['map']
            if road=='secret' and level!=9:continue
            cut=ending['step']-ending['tic']//2
            prefix=actions[:cut]
            prefix[-1]=flagged(prefix[-1],VIEW)
            tail=[flagged(x,VIEW|PCM) for x in actions[cut:cut+120]]
            exe=Path(tmp)/'chocolate-e1.exe'
            slot=exe.with_suffix('.sav')
            saves=[]
            for src,dest in [(0,1),(1,0)]:
                shutil.copyfile(originals[src],exe)
                expected=play(exe,prefix+tail,first,0)[-121:]
                assert expected[0].map==level and expected[0].hp>0
                if slot.exists():slot.unlink()
                play(exe,prefix+[button(SAVE)],first,0)
                saved=slot.read_bytes()
                saves.append(saved)
                assert saved[:4]==b'E1S1' and not slot.with_suffix('.sav.tmp').exists()
                shutil.copyfile(originals[dest],exe)
                actual=play(exe,[button(LOAD)]+tail,9,4)
                assert len(actual)==len(expected)==121
                for k,(a,b) in enumerate(zip(expected,actual)):
                    assert sample(a)==sample(b),(level,src,k,'state')
                    if k:
                        assert a.pcm==b.pcm,(level,src,k,'audio')
                        assert a.view==b.view,(level,src,k,'view')
                assert slot.read_bytes()==saved
            assert saves[0]==saves[1]
            out['saves'].append(dict(level=level,tick=expected[0].tic,bytes=len(saved),sha256=digest(saved),
                                     same_bytes=True,loaded_both_ways=True,matching_ticks_each_way=120))
            print('E1M%d'%level,expected[0].tic,len(saved),'bytes, both directions passed',flush=True)
assert [x['level'] for x in out['saves']]==list(range(1,10))
args.out.write_text(json.dumps(out,indent=2)+'\n')
