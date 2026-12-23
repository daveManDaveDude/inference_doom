# SPDX-License-Identifier: GPL-2.0-or-later
"""Black-box checks on a temporary copy of the final PE. No developer game modes."""
from control import *
import json,shutil,tempfile,sys,argparse
parser=argparse.ArgumentParser()
parser.add_argument('exe',type=Path,nargs='?',default=ROOT/'output/smallcode/chocolate-e1.exe')
parser.add_argument('--window',action='store_true')
parser.add_argument('--long',action='store_true')
args=parser.parse_args()
original=args.exe.resolve()
report={'sha256':digest(original.read_bytes())}
temp=tempfile.TemporaryDirectory(dir=ROOT/'proof')
exe=Path(temp.name)/original.name
shutil.copyfile(original,exe)
save=exe.with_suffix('.sav')
screens=ROOT/'proof/screens'
def play_it(actions,level=1,skill=2,files=False):
    return play(exe,actions,level,skill,files)
def check(name,*details):
    print(name,*details,flush=True)
    report[name]=details if details else True
def still(n):return [button()]*n
def snap(key,frame):
    png(screens/(key+'.png'),frame.rgb)
def values(s):return s[:24]+s[26:28]+s[33:34]+s[37:40]+s[42:43]+s[44:48]
def shots(seq):return b''.join(z.pcm or b'' for z in seq)

subprocess.run([exe,'-selftest'],check=True,timeout=8,cwd=exe.parent)
assert set(exe.parent.iterdir())=={exe}
check('Standalone self-test')
if args.window:
    subprocess.run([exe,'-windowtest'],check=True,timeout=15,cwd=exe.parent)
    w=struct.unpack('<53i',(exe.parent/'window.bin').read_bytes())
    assert w[48:50]==(70,70) and w[2]==70 and w[14]==48 and w[6]!=1073741824 and w[40] and w[41]
    if w[51]:assert w[50]>0
    check('Hidden native window. Ticks, blits, audio blocks, wave and MIDI devices',*w[48:])
seen=set()
for level in range(1,10):
    for skill in range(5):
        seq=play_it([button(VIEW)]+still(33)+[button(RGB)],level,skill)
        s=seq[0]
        assert (s.map,s.skill,s.hp,s.armor,s.gun,s.bullets,s.owned)==(level,skill,100,0,1,50,3)
        assert (s.track,s.history,s.cards)==(level,1,0)
        assert len(set(s.view))>24
        assert seq[-1].events>0
        if skill==2:
            snap('map%d'%level,seq[-1])
            seen.add(digest(seq[-1].rgb))
assert len(seen)==9
check('Map and skill combinations',45)

seq=[button(VIEW|PCM|RGB,25)]*5+press(ESC,DOWN,RIGHT,DOWN,LEFT,LEFT,UP,ENTER)+still(25)+[button(VIEW|PCM|RGB)]
x=play_it(seq)
assert x==play_it(seq,files=True)
assert (x[-1].map,x[-1].skill,x[-1].menu)==(2,0,0)
check('File replay equals pipe replay including frame and audio bytes')
x=play_it([button(f=25)]*10+[button(PAUSE)]+[button(PCM,f=25)]*35+[button(PAUSE),button(VIEW),button(MAP|RGB),button(ESC|RGB)]+[button(f=25)]*5)
assert x[9][:24]==x[45][:24] and x[45].paused and not any(shots(x))
assert x[48].automap and x[49].menu and x[-1].tic==x[48].tic
x=play_it(press(ESC|RGB,UP,UP,ENTER|RGB,ESC,ESC))
assert (x[1].menu,x[7].menu,x[9].menu,x[11].menu)==(1,2,1,0)
snap('menu',x[1]);snap('controls',x[7])
x=play_it(press(ESC,DOWN,DOWN,DOWN,RIGHT,DOWN,ENTER,ESC))
assert x[-1].mute and x[-1].music and not x[-1].menu
x=play_it([button(VIEW)]*5+[button(MAP|RGB)]+[button(PLUS)]*34+[button(RGB)]+[button(MINUS)]*50+[button(RGB),button(MAP|RGB)])
normal,large,small,back=x[5],x[40],x[-2],x[-1]
assert normal.automap and large.automap and small.automap and not back.automap
def lit(s):return sum(b!=0 for b in s.rgb[:168*320*4])
assert lit(large)>lit(normal)>lit(small)>100
snap('automap',normal);snap('zoom',large)
x=play_it(press(MOUSE,FULL,MOUSE,RESTART))
assert x[1].mouse and not x[-1].mouse and x[-1].tic==0 and x[-1].bullets==50
check('Pause, menu, controls, skill, map change, mouse flag, restart and visible automap zoom')
x=play_it([button()]*5+[button(MUSIC)]+still(70)+[button(MUSIC)]+still(70))
assert x[5].events==x[75].events and x[-1].events>x[75].events
x=play_it(still(20)+[button(FIRE|PCM)]*25)
y=play_it([button(MUTE)]+still(19)+[button(FIRE|PCM)]*25)
assert any(shots(x)) and not any(shots(y)) and x[-1].bullets==y[-1].bullets<50
check('PCM effects, music events and independent mutes')
for skill in range(5):
    s=play_it([button(GOD|ARSENAL)],1,skill)[0]
    assert (s.cheat!=0)==(skill!=4)
    assert (s.owned,s.armor,s.cards,s.bullets)==((159,200,7,200) if skill!=4 else (3,0,0,50))
check('Two cheats on four skills and disabled on Nightmare')
for slot,gun in ((ONE,7),(ONE,0),(TWO,1),(THREE,2),(FOUR,3),(FIVE,4)):
    actions=[button(ARSENAL|GOD)]+still(22)+[button(slot)]+still(32)
    if gun==0: actions+=[button(ONE)]+still(32)
    x=play_it(actions+[button(FIRE|PCM)]+[button(PCM)]*15+[button(VIEW|RGB)])
    s=x[-1]
    assert s.gun==gun and s.hp==100
    if gun!=0: assert any(shots(x))
    else: assert x[-17].state!=x[-18].state and x[-13].rnd!=x[-18].rnd
    expected={1:(199,50,50),2:(200,49,50),3:(198,50,50),4:(200,50,49)}
    if gun in expected:assert (s.bullets,s.shells,s.rockets)==expected[gun]
    snap('weapon%d'%gun,s)
    if gun==4:
        hold=play_it(actions+[button(FIRE)]*55+still(8)+[button(FIRE)]+still(12))
        assert hold[-14].rockets==49 and hold[-1].rockets==48
check('Six weapons with fist/chainsaw toggle and fresh-press rocket fire')

level,skill,inputs=demo(1)
end=play_it(inputs+[button(USE)]+still(2),level,skill)
assert end[len(inputs)-1].hp==0 and end[-1].hp==100 and end[-1].tic<5
assert end[-1].bullets==50 and end[-1].map==level
check('Death and pistol restart after DEMO1')
level,skill,inputs=demo(3)
cut=1450
prefix=inputs[:cut-1]+[(*inputs[cut-1][:3],inputs[cut-1][3]|VIEW)]
tail=[(f,s,t,b|VIEW|PCM) for f,s,t,b in inputs[cut:cut+120]]
original_run=play_it(prefix+tail,level,skill)
mem=play_it(prefix+[button(SAVE)]+still(11)+[button(LOAD)]+tail,level,skill)
assert save.exists() and not save.with_suffix('.sav.tmp').exists()
fresh=play_it([button(LOAD)]+tail,9,4)
for run in (mem[-121:],fresh):
    for idx,(a,b) in enumerate(zip(original_run[-121:],run)):
        assert values(a)==values(b),(idx,values(a),values(b))
        if idx>0:
            assert a.pcm==b.pcm,('sound after load',idx)
            assert a.view[:53760]==b.view[:53760],('picture after load',idx)
check('Memory and fresh-process quickload, then 120 states, views and PCM blocks',save.stat().st_size)
stored=save.read_bytes()
for bad in (stored[:64],stored[:-1],stored+b'\0',stored[:8]+b'\xfe'+stored[9:]):
    save.write_bytes(bad)
    shot=play_it([button(LOAD),button()],4,1)
    assert (shot[-1].map,shot[-1].skill,shot[-1].tic)==(4,1,1)
check('Four corrupt saves rejected')
x=play_it([button(ARSENAL|GOD|VIEW)]+still(10)+[button(MAP|RGB)]+[button(PLUS)]*16+[button(RGB),button(SAVE),button(MAP),button(RESTART),button(LOAD|VIEW)])
y=play_it([button(LOAD|VIEW)],5,4)
assert values(x[-1])==values(y[-1])==values(x[-5])
assert x[-1].automap and y[-1].automap and x[-1].view[:53760]==y[-1].view[:53760]
check('Automap, zoom, inventory and cheats survive quickload')
if args.long:
    prior=save.read_bytes()
    stream=commands([button()]*131073+[button(SAVE),button(RESTART),button(LOAD)])
    r=subprocess.run([exe,'-stream'],input=stream,stdout=-1,cwd=exe.parent,timeout=150)
    assert r.returncode==0 and len(r.stdout)==131076*192
    assert fields.unpack_from(r.stdout,len(r.stdout)-192)[2]==131073 and prior==save.read_bytes()
    check('Memory-only save above disk limit',131073)
temp.cleanup()
(original.parent/'controls.json').write_text(json.dumps(report,indent=2)+'\n')
