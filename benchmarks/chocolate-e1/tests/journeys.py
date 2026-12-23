# SPDX-License-Identifier: GPL-2.0-or-later
"""Run input-only journeys on the measured PE. Hash every state, PCM block and colour frame."""
from control import *
from contextlib import ExitStack
import tempfile, argparse, json, sys
parser=argparse.ArgumentParser()
parser.add_argument('exe',type=Path,nargs='?',default=ROOT/'output/smallcode/chocolate-e1.exe')
parser.add_argument('--reference',type=Path,help='Require the same hashes as a prior run')
parser.add_argument('--no-pixels',action='store_true')
args=parser.parse_args()
exe=args.exe.resolve()
def verify(road,initial,skill,expected,health):
    actions=route(road)
    flagged=[(f,s,t,b|PCM|(0 if args.no_pixels else RGB)) for f,s,t,b in actions]
    states=hashlib.sha256()
    sounds=hashlib.sha256()
    pictures=hashlib.sha256()
    exits=[]
    maps=[]
    scenes=set()
    log=[]
    count=0
    with tempfile.TemporaryDirectory(dir=ROOT/'proof') as td:
        path=Path(td)
        inp=path/'controls.bin'
        inp.write_bytes(commands(flagged,initial,skill))
        with inp.open('rb') as f,subprocess.Popen([exe,'-stream'],stdin=f,stdout=-1,cwd=path) as pg:
            for i,a in enumerate(flagged):
                raw=pg.stdout.read(192)
                assert len(raw)==192,(i,pg.poll())
                audio=pg.stdout.read(630)
                frame=pg.stdout.read(256000) if not args.no_pixels else b''
                assert len(audio)==630 and (args.no_pixels or len(frame)==256000)
                states.update(raw)
                sounds.update(audio)
                pictures.update(frame)
                s=State(*fields.unpack(raw),None,None,None)
                log.append(s)
                assert not s.cheat and s.hp>0 and s.skill==skill and not s.menu and not s.paused
                if not maps or (s.map!=maps[-1] and s.scene==0):maps.append(s.map)
                if s.scene in (1,2) and s.age==0:
                    exits.append(dict(map=s.map,tic=s.tic,step=i+1,health=s.hp,kills=s.kills,items=s.items,
                            secrets=s.secrets,ammo=[s.bullets,s.shells,s.rockets],cards=s.cards,visited=s.visited,
                            weapon=s.gun,owned=s.owned,scene=s.scene,destination=s.destination))
                    assert s.track==(10 if s.scene==1 else 11)
                if s.scene==3 and s.age==0:
                    assert s.destination==exits[-1]['destination']
                if s.scene==0 and i and log[i-1].scene==3:
                    assert s.map==exits[-1]['destination']
                    assert (s.hp,s.armor,s.owned,s.bullets,s.shells,s.rockets)==tuple(log[i-1][k] for k in (10,11,38,14,15,16))
                    assert not s.cards
                scenes.add(s.scene)
                if frame:
                    if (s.scene==1 and s.age==10) or (s.scene==3 and s.age==3) or \
                       (s.scene==2 and s.age==1399) or (s.scene==4 and s.age==14) or \
                       (s.map==8 and not s.scene and s.tic in (1150,1900,2500)) or \
                       (s.map==9 and not s.scene and s.tic==210):
                        png(ROOT/'proof/screens'/f'{road}-m{s.map}-s{s.scene}-{s.tic}.png',frame)
            assert not pg.stdout.read(1) and pg.wait(timeout=5)==0
    assert [x['map'] for x in exits]==expected
    assert exits[-1]['health']==health and exits[-1]['visited']==sum(1<<(i-1) for i in expected)
    if road=='episode':
        assert sorted(scenes)==[0,1,2,3,4] and maps==expected+[1] and s.hp==100 and s.owned==3
    else:assert sorted(scenes)==[0,1,3] and maps==expected+[4 if road=='secret' else 2]
    print(road,len(log),'ticks, maps',maps,'exit health',[x['health'] for x in exits],flush=True)
    return dict(ticks=len(log),state=states.hexdigest(),pcm=sounds.hexdigest(),
                rgb=pictures.hexdigest() if not args.no_pixels else None,exits=exits,maps=maps)
report={'executable_sha256':digest(exe.read_bytes()),'routes':{}}
for road,init,skill,expected,health in [('hangar',1,2,[1],16),('secret',3,0,[3,9],39),('episode',1,0,list(range(1,9)),1)]:
    report['routes'][road]=verify(road,init,skill,expected,health)
out=exe.parent/('routes-quick.json' if args.no_pixels else 'routes.json')
out.write_text(json.dumps(report,indent=2)+'\n')
if args.reference:
    r=json.loads(args.reference.read_text())['routes']
    for k,stats in report['routes'].items():
        for f,n in stats.items():
            if n is not None:assert n==r[k][f],(k,f,n,r[k][f])
    print('All requested hashes agree with',args.reference)
