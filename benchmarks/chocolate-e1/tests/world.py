# SPDX-License-Identifier: GPL-2.0-or-later
"""Boss, Nightmare, late-game save and stream checks on the release executable."""
from control import *
import tempfile,sys,shutil,json
original=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'output/smallcode/chocolate-e1.exe'
report={'sha256':digest(original.read_bytes())}
td=tempfile.TemporaryDirectory(dir=ROOT/'proof')
exe=Path(td.name)/original.name
shutil.copyfile(original,exe)
def detail(seq,skill):
    path=exe.parent/'world.input'
    payload=commands(seq,1,skill)
    path.write_bytes(b'E1D1'+payload[4:])
    with path.open('rb') as fi,subprocess.Popen([exe,'-stream'],stdin=fi,stdout=-1,cwd=exe.parent) as p:
        for idx in range(len(seq)):
            v=fields.unpack(p.stdout.read(192))
            n=struct.unpack('<I',p.stdout.read(4))[0]
            assert 6<n<=32767
            data=p.stdout.read(n*4)
            assert len(data)==4*n
            h=struct.unpack_from('<6i',data)
            actors=struct.iter_unpack('<10i',data[24+h[5]*16:])
            yield State(*v,None,None,None),data,actors
        assert not p.stdout.read(1) and p.wait(timeout=5)==0
episode=route('episode')
assert len(episode)==28065
alive=3
falls=[]
first_lower=None
floor=None
for i,(s,data,actors) in enumerate(detail(episode[:26634],0),1):
    if s.map!=8:continue
    barons=[a for a in actors if a[9]==3003]
    assert len(barons)==2
    n=sum(a[4]>0 for a in barons)
    floor=struct.unpack_from('<i',data,24+30*16)[0]//65536
    if n:assert floor==208
    if n!=alive:
        assert n==alive-1
        falls.append([s.tic,n])
        alive=n
    if floor<208 and first_lower is None:first_lower=s.tic
assert alive==0 and first_lower>falls[-1][0] and floor==-136 and s.scene==2
print('Barons by tick',falls,'sector 666 starts falling',first_lower,'ends at',floor,flush=True)
report['barons']=falls
report['gate']=[first_lower,floor]
night=route('respawn')
assert len(night)==560
for move in (25,0):
    seq=night+[button(f=move)]*12+[button()]*101
    for s,data,actors in detail(seq,4):
        if s.tic<560:continue
        assert s.hp>0 and s.shells==11 and s.kills==4 and not s.cheat
        target=[a for a in actors if a[9]==9 and (a[0],a[1])==(240<<16,-3376<<16)]
        assert len(target)==1 and (target[0][4]>0)==(move!=0 and s.tic==673)
    print('Nightmare tick',s.tic,'clear' if move else 'blocked','shotgunner health',target[0][4])
    report['clear' if move else 'blocked']=[s.tic,target[0][4]]
assert s.tic==673
# Carry weapons, armour, backpack and statistics through five level changes.
def props(s):return s[:24]+s[26:28]+s[33:34]+s[37:40]+s[42:43]+s[44:48]
cut=15239
prefix=episode[:cut]
tail=[(f,q,t,b|VIEW|PCM) for f,q,t,b in episode[cut:cut+120]]
# Render immediately before the save. Rendering records visible automap lines.
prefix[-1]=(*prefix[-1][:3],prefix[-1][3]|VIEW)
expected=play(exe,prefix+tail,1,0)[-121:]
before=expected[0]
assert before.cards==7 and before.map==6 and before.visited==31
memory=play(exe,prefix+[button(SAVE)]+[button(f=25)]*8+[button(LOAD)]+tail,1,0)[-121:]
fresh=play(exe,[button(LOAD)]+tail,9,4)
for r in (memory,fresh):
    assert len(r)==len(expected)
    for i,(a,b) in enumerate(zip(expected,r)):
        assert props(a)==props(b),(i,props(a),props(b))
        if i:
            assert a.pcm==b.pcm,(i,'PCM')
            assert a.view==b.view,(i,'view',sum(c!=d for c,d in zip(a.view,b.view)))
print('Central Processing save. All keys, inventory, 120 states, 120 indexed frames and 120 PCM blocks matched twice.')
report['central_processing']=[cut,before.tic,before.cards,before.visited,120]
header=commands([])
cases=[(header+bytes(3),26),(b'bad',20),(commands([],10,2),None),(commands([],1,5),None),(commands([button(f=51)]),21)]
for data,code in cases:
    p=subprocess.run([exe,'-stream'],input=data,stdout=-1,cwd=exe.parent,timeout=8)
    assert not p.stdout and (p.returncode==code if code else 1000<p.returncode<2000)
print('Five malformed inputs rejected.')
report['bad_stream_cases']=len(cases)
td.cleanup()
(original.parent/'world.json').write_text(json.dumps(report,indent=2)+'\n')
