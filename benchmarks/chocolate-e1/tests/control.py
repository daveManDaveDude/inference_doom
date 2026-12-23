# SPDX-License-Identifier: GPL-2.0-or-later
"""Drive the Win32 release through its normal command stream and capture frames."""
from pathlib import Path
from collections import namedtuple
import struct,subprocess,hashlib,zlib
ROOT=Path(__file__).resolve().parents[1]
(ROOT/'proof').mkdir(exist_ok=True)
(UP,DOWN,LEFT,RIGHT,STRAFE_L,STRAFE_R,RUN,FIRE,USE,MAP,ESC,ENTER,ONE,TWO,THREE,
 FOUR,FIVE,SAVE,LOAD,MUTE,MOUSE,RESTART,FULL,MUSIC,PLUS,MINUS,PAUSE,GOD,ARSENAL,
 VIEW,PCM,RGB)=(1<<n for n in range(32))
State=namedtuple('State','map skill tic x y z angle dx dy dz hp armor gun pending bullets shells rockets kills items secrets rnd viewz weapon_tics state scene age destination visited menu selected choice difficulty paused automap mute music mouse cheat owned cards sounds events track alert history dead exit chainsaw view pcm rgb')
fields=struct.Struct('<48i')
cmd=struct.Struct('<bbhI')
def button(b=0,f=0,s=0,t=0):
    return (f,s,t,b)
def press(*keys):
    return [button(k) for b in keys for k in (0,b)]
def commands(actions,level=1,skill=2):
    return struct.pack('<4sii',b'E1I1',level,skill)+b''.join(cmd.pack(*a) for a in actions)
def decode(data,actions):
    out=[]
    pos=0
    for f,s,t,b in actions:
        vals=fields.unpack_from(data,pos)
        pos+=fields.size
        parts=[]
        for flag,size in ((VIEW,64000),(PCM,630),(RGB,256000)):
            parts.append(data[pos:pos+size] if b&flag else None)
            if b&flag:pos+=size
        out.append(State(*vals,*parts))
    assert pos==len(data),(pos,len(data))
    return out
def play(exe,actions,level=1,skill=2,files=False):
    data=commands(actions,level,skill)
    if files:(exe.parent/'controls.bin').write_bytes(data)
    p=subprocess.run([exe,'-replay' if files else '-stream'],input=None if files else data,
                     stdout=subprocess.PIPE,cwd=exe.parent,timeout=90)
    assert p.returncode==0,('Replay exit',p.returncode,len(p.stdout),level,skill)
    return decode((exe.parent/'capture.bin').read_bytes() if files else p.stdout,actions)
def png(name,bgra):
    assert len(bgra)==320*200*4 and len(set(bgra))>12
    name=Path(name)
    name.parent.mkdir(exist_ok=True,parents=True)
    def chunk(kind,d):
        return struct.pack('>I',len(d))+kind+d+struct.pack('>I',zlib.crc32(kind+d))
    rgb=bytearray(320*200*3)
    for i in range(3):rgb[i::3]=bgra[2-i::4]
    pixels=b''.join(b'\0'+rgb[i:i+960] for i in range(0,len(rgb),960))
    name.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',320,200,8,2,0,0,0))
                     +chunk(b'IDAT',zlib.compress(pixels,9))+chunk(b'IEND',b''))
def demo(i):
    inp=(ROOT/'proof'/f'guarded{i}'/'controls.bin').read_bytes()
    magic,level,skill=struct.unpack_from('<4sii',inp)
    assert magic==b'E1I1'
    return level,skill,[(f,s,t,b&~VIEW) for f,s,t,b in cmd.iter_unpack(inp[12:])]
def digest(data):return hashlib.sha256(data).hexdigest()

def route(name):
    actions=[]
    for row in (ROOT/'tests/routes'/(name+'.txt')).read_text().splitlines():
        n,f,s,t,b=map(int,row.split())
        assert n>=1 and abs(f)<=50 and abs(s)<=40 and abs(t)<=32768 and b in (0,FIRE,USE,FIRE|USE)
        actions+=[button(b,f,s,t)]*n
    return actions
