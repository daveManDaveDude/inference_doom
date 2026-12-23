# SPDX-License-Identifier: GPL-2.0-or-later
"""Check every real instruction boundary, direct transfer and HIGHLOW field
in every copy, skipping only the explicitly specified one or three pad bytes.
"""
import csv,re,subprocess
from standalone import image,manual,here,NEW,json,digest,Path
from checks import audit
dump=r'C:\msys64\mingw32\bin\objdump.exe'
audit.audit(dump,False)
base,orig,rel=image.check_image()
old={base+k:(b,op) for k,b,op in audit.decode(dump,base,orig)}
labels,_,_=audit.annotations()
lo,hi=0x4022d3,0x402479
assert base+labels['@pickup']==lo and hi-lo==422
manifest=json.loads(Path('standalone.json').read_text())
stats={r['name']:r for r in csv.DictReader(open('sizes.csv'))}
if 'balanced' in manifest:
    stats['balanced']=next(r for r in csv.DictReader(open('holdout_sizes.csv')) if r['name']=='balanced')
def check_target(name,pc,ins):
    m=re.fullmatch(r'(?:j\w+|call|loop\w*)\s+0x([0-9a-f]+)(?:\s+<.*>)?',ins)
    if not m:return
    dst=int(m[1],16)
    if dst not in allcode:raise ValueError((name,hex(pc),ins))
    if lo<=pc<hi:
        if not lo<=dst<hi:
            assert ins.startswith('call') and dst==0x4031f5
            leaves.append(pc)
        else:assert not ins.startswith('call')
    elif lo<=dst<hi:enters.append((pc,dst))
    branches.append(pc)
def decoded(file,raw,start,end):
    command=[dump,'-d','-z','-j','.text','-M','intel','--insn-width=16',
             '--start-address='+hex(start),'--stop-address='+hex(end),file]
    listing=subprocess.check_output(command,text=True)
    pos=start
    for match in re.finditer(r'^\s*([0-9a-f]+):\s*\t([0-9a-f ]+)\t(.*)',listing,re.M):
        addr,b,op=int(match[1],16),bytes.fromhex(match[2]),match[3].strip()
        assert addr==pos and b and b==raw[addr-base+0x400:addr-base+0x400+len(b)]
        assert op and '(bad)' not in op and '.byte' not in op
        if not lo<=addr<hi:assert old[addr]==(b,op)
        yield addr,(b,op)
        pos+=len(b)
    assert pos==end
result={}
for name,record in manifest.items():
    f=record['file']
    raw=Path(f).read_bytes()
    assert digest(raw)==record['sha256']
    _,_,sections=image.check_layout(raw)
    size,_,_,offset,_=sections[b'.reloc']
    fix={r+0x400000 for r in image.relocations(raw,offset,size) if 0x1000<=r<0x4d40}
    end=lo+record['pickup_bytes']
    assert raw[0x16d3+record['pickup_bytes']:0x1879]==NEW[name][1]
    allcode=dict(decoded(f,raw,base,end))
    allcode.update(decoded(f,raw,hi,base+len(orig)))
    pickup={pc for pc in allcode if lo<=pc<hi}
    assert len(pickup)==int(stats[name]['static_body'])
    assert len(allcode)==len(old)-141+len(pickup)
    branches=[];enters=[];leaves=[];found=set()
    for pc,(b,op) in allcode.items():
        check_target(name,pc,op)
        for val in re.findall(r'0x[0-9a-f]+',op):
            x=int(val,16)
            if x in (0x800000,0x921224,0x922cc1):continue
            if (x==base+labels['@wndproc'] or 0x400290<=x<0x4003ac or
                0x410000<=x<0x410100 or 0x500000<=x<=0xa20000):
                found.add(pc+b.index(x.to_bytes(4,'little')))
    assert len(found)==564 and found==fix
    assert enters==[(0x402d20,lo)] and leaves==[lo+record['relative_sound_call']]
    assert allcode[max(pickup)][1].startswith('jmp')
    assert sum(len(b) for b,_ in allcode.values())==record['machine_code_bytes']
    result[name]=dict(instructions=len(allcode),code_bytes=record['machine_code_bytes'],
                   branches=len(branches),code_fixups=len(found),pickup_instructions=len(pickup),
                   pickup_branches=len(pickup.intersection(branches)),external_callers=len(enters))
    print(f,result[name])
Path('game_audit.json').write_text(json.dumps(result,indent=2)+'\n')
