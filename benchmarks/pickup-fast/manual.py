"""Literal test functions. The linker only allocates a blank harness section.
Every instruction, branch, reference and preferred address is specified in hex.
No encoder, code generator or label resolver is used for the hand-written code.
"""
from pathlib import Path
import struct
start=0x4a0000
limit=0x4fc000
def literal(path):
    # Only the mechanism test reuses these two spans of literal release bytes.
    if path=='original-z':return Path('../DOOM.exe').read_bytes()[0x1701:0x182a]
    if path=='original-finish':return Path('../DOOM.exe').read_bytes()[0x182f:0x1879]
    return bytes.fromhex(' '.join(s.split('#')[0] for s in Path(path).read_text().splitlines()))
def records(path):
    sets={}
    for ln in Path(path).read_text().splitlines():
        ln=ln.split('#')[0].strip()
        if not ln:continue
        if ln.startswith('@'):
            n,va,*rel=ln[1:].split()
            sets[n]=(int(va,16),[int(s,16) for s in rel],[])
        elif ln.startswith('+'):sets[n][-1].append(literal(ln[1:]))
        else:sets[n][-1].append(bytes.fromhex(ln))
    return sets
def candidates(mode):
    return {n:(va,rel,b''.join(lines))
            for n,(va,rel,lines) in records(mode+'.hex').items()}
def prep(mode):
    # Define external symbols at the test addresses, reserving only zeroes.
    asm=['.section .hand,"xr"']
    specs={}
    prev=start
    for n,(va,rel,raw) in candidates(mode).items():
        assert prev<=va and va+len(raw)<limit and len(raw)<=422
        assert len(rel)==len(set(rel))==(9 if n.startswith(('eager_','defer_')) else 8)
        prev=va+len(raw)
        for off in rel:
            target=struct.unpack_from('<I',raw,off)[0]
            assert target in (0x50014c,0x500180,0xa00070,0xa00044,0xa00088,
                              0x400290,0x4002f4,0xa00208,0xa02640,0xa02000), (n,off,hex(target))
        asm+=['.org '+hex(va-start),'.globl _'+n,'_'+n+':','.space '+str(len(raw))]
        specs[n]=dict(section='.hand',entry='_'+n,native=True,hand=mode,va=va,
                      code_object_bytes=len(raw),fixups=rel)
    Path('slots.S').write_text('\n'.join(asm)+'\n')
    return specs
def insert(pe,sections,specs,blocks):
    rva,offset,size=sections['.hand']
    assert rva+0x300000==start
    mode=next(v['hand'] for v in specs.values() if 'hand' in v)
    for n,(va,rel,raw) in candidates(mode).items():
        spec=specs[n]
        assert spec['va']==va and len(raw)==spec['code_object_bytes'] and spec['fixups']==rel
        at=offset+va-start
        assert not any(pe[at:at+len(raw)]) and va-start+len(raw)<=size
        pe[at:at+len(raw)]=raw
        for delta in rel:
            r=va+delta-0x300000
            group=blocks.setdefault(r&~4095,set())
            word=0x3000|(r&4095)
            assert word not in group
            group.add(word)
