# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare the actual stripped E1 executable and the upstream observer, byte for byte."""
import struct,sys,subprocess,hashlib,json,os,argparse,contextlib
from pathlib import Path
base=Path(__file__).resolve().parents[1]
os.chdir(base)
parser=argparse.ArgumentParser()
parser.add_argument('exe',type=Path,nargs='?',default=Path('output/smallcode/chocolate-e1.exe'))
parser.add_argument('--wad',type=Path,default=Path('../../third_party/doom_shareware/doom1.wad'))
parser.add_argument('--all',action='store_true',help='Also measure the three controls with vanilla allocation')
a=parser.parse_args()
exe=a.exe.resolve()
wad=a.wad
measure_all=a.all
data=wad.read_bytes()
assert hashlib.sha256(data).hexdigest()=='1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771'
n,o=struct.unpack_from('<II',data,4)
w={name.strip(b'\0').decode():data[p:p+l] for p,l,name in struct.iter_unpack('<II8s',data[o:o+n*16])}
result={'sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'demos':[]}
for i in range(1,4):
    raw=w['DEMO%d'%i]
    assert raw[0]==109 and raw[2]==1 and raw[-1]==128
    folder=base/'proof'/f'guarded{i}'
    inp=folder/'controls.bin'
    controls=bytearray(struct.pack('<4sii',b'E1I1',raw[3],raw[1]))
    rows=list(struct.iter_unpack('<bbbB',raw[13:-1]))
    for j,(f,s,t,b) in enumerate(rows):
        assert b<4
        controls+=struct.pack('<bbhI',f,s,t*256,b*128|(0x20000000 if j else 0))
    inp.write_bytes(controls)
    same=[0,0,0,0]
    states=hashlib.sha256()
    views=hashlib.sha256()
    mismatch={}
    extra={}
    with inp.open('rb') as fi,(folder/'reference.bin').open('rb') as expected,(folder/'states.bin').open('rb') as ticks,contextlib.ExitStack() as stack:
        files={}
        if measure_all:
            for label,mode in [('default','demo'),('repeat','cached'),('mapped','mapped')]:
                other=base/'proof'/f'{mode}{i}'
                assert (other/'states.bin').read_bytes()==(folder/'states.bin').read_bytes()
                files[label]=stack.enter_context((other/'reference.bin').open('rb'))
                extra[label]={'differing_frames':0,'differing_pixels':0,'hud_differences':0}
            extra['stock_run_variation']={'differing_frames':0,'differing_pixels':0,'hud_differences':0}
        with subprocess.Popen([exe,'-stream'],stdin=fi,stdout=subprocess.PIPE,cwd=folder) as p:
            for k in range(len(rows)):
                a=ticks.read(96)
                info=p.stdout.read(192)
                if len(info)!=192: raise RuntimeError((k,p.wait(),len(info)))
                b=info[:96]
                states.update(b)
                if a==b: same[0]+=1
                elif 'state' not in mismatch:
                    diff=[(j,x,y) for j,(x,y) in enumerate(zip(struct.unpack('<24i',a),struct.unpack('<24i',b))) if x!=y]
                    mismatch['state']=(k+1,diff)
                if not k:continue
                recorded=expected.read(96)
                assert a==recorded
                x,y=expected.read(64000),p.stdout.read(64000)
                assert len(x)==len(y)==64000
                if files:
                    controls={key:stream.read(64096) for key,stream in files.items()}
                    for key,metrics in extra.items():
                        if key=='stock_run_variation':
                            xx,yy=controls['default'][96:],controls['repeat'][96:]
                        else:
                            assert controls[key][:96]==a
                            xx,yy=controls[key][96:],y
                        assert len(xx)==len(yy)==64000
                        if xx!=yy:
                            metrics['differing_frames']+=1
                            metrics['differing_pixels']+=sum(c!=d for c,d in zip(xx,yy))
                            metrics['hud_differences']+=int(xx[53760:]!=yy[53760:])
                views.update(y)
                if x==y:same[1]+=1
                for n,(part,start,end) in enumerate([('world',0,53760),('hud',53760,64000)],2):
                    if x[start:end]==y[start:end]:same[n]+=1
                    elif part not in mismatch:
                        diff=[j for j in range(start,end) if x[j]!=y[j]]
                        mismatch[part]=(k+1,len(diff),[(j%320,j//320,x[j],y[j]) for j in diff[:6]])
                        (folder/f'{part}-stock.raw').write_bytes(x)
                        (folder/f'{part}-e1.raw').write_bytes(y)
            assert not ticks.read(1) and not expected.read(1) and not p.stdout.read(1)
            assert p.wait(timeout=10)==0
    record=dict(demo=i,map=raw[3],ticks=len(rows),frames=len(rows)-1,
                exact_states=same[0],exact_frames=same[1],exact_world=same[2],exact_status_bar=same[3],
                states_sha256=states.hexdigest(),frames_sha256=views.hexdigest(),first_mismatches=mismatch,controls=extra)
    if extra:print('Unmodified allocation controls (frames, pixels):',[(k,v['differing_frames'],v['differing_pixels']) for k,v in extra.items()])
    print(f'DEMO{i} E1M{raw[3]} {len(rows)} tics, {len(rows)-1} frames. Exact state, frame, world, status bar:',same,mismatch,flush=True)
    result['demos'].append(record)
(exe.parent/'demos.json').write_text(json.dumps(result,indent=2)+'\n')
assert not any(x['first_mismatches'] for x in result['demos'])
