"""Verify the isolated replay harness against the unmodified Inference reference hashes."""
from pathlib import Path
import sys,struct,os,json,subprocess,hashlib
root=Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0,str(root.parent.parent))
from checks.verify import REFERENCE
from checks.play import route
def sha(d):return hashlib.sha256(d).hexdigest()
routes=[('e1m1',1,2),('episode',1,0),('secret',3,0)]
raw=bytearray()
sizes={}
for n,level,skill in routes:
    seq=route(n)
    sizes[n]=len(seq)
    raw+=struct.pack('<III',level,skill,len(seq))
    raw+=b''.join(struct.pack('<Ii',k,t) for k,t in seq)
Path('commands.dat').write_bytes(raw)
result={}
pixels='--pixels' in sys.argv
selected=set(sys.argv[1:])-{'--pixels'}
for idx,impl in enumerate(['astra',*json.loads(Path('variants.json').read_text())]):
    if selected and impl not in selected:continue
    p=subprocess.run([str(root/'capture.exe'),str(idx),'commands.dat',*(['pixels'] if pixels else [])],capture_output=True,timeout=300)
    print(impl,p.returncode,p.stdout.decode(),p.stderr.decode(),flush=True)
    assert p.returncode==0,(hex(p.returncode),impl)
    rec={}
    for typ,length,hashnum in [('state',128,0),('sound',630,1)]:
        with open(typ+'.dat','rb') as f:
            for n,count in sizes.items():
                b=f.read(length*count)
                rec.setdefault(n,dict(ticks=count))[typ]=sha(b)
                assert sha(b)==REFERENCE[n][hashnum],(n,typ,sha(b),REFERENCE[n][hashnum])
            assert f.read()==b''
    if pixels:
        with open('framehash.dat','rb') as f:
            for n in sizes:
                rec[n]['frame']=f.read(32).hex()
                assert rec[n]['frame']==REFERENCE[n][2],(n,rec[n]['frame'],REFERENCE[n][2])
            assert f.read()==b''
    print(impl,sum(sizes.values()),('state, audio and pixels' if pixels else 'state and audio'),'matched',flush=True)
    result[impl]=rec
Path(('trial' if selected else 'pixels' if pixels else 'routes')+'.json').write_text(json.dumps(result,indent=2)+'\n')
if not pixels:print('Trace',Path('calls.dat').stat().st_size,'bytes')
