# SPDX-License-Identifier: GPL-2.0-or-later
"""Account for every raw PE byte, HIGHLOW entry and linear .text disassembly row."""
from pathlib import Path
import hashlib,struct,subprocess,re,argparse,json,collections
def digest(data):
    return hashlib.sha256(data).hexdigest()
def sweep(exe,body,start):
    dump=subprocess.check_output(['objdump.exe','-d','-z','-j','.text','--insn-width=16','-M','intel',exe])
    rows=re.findall(rb'^\s*([0-9a-f]+):\t([0-9a-f ]+)\t([^\r\n]+)',dump,re.M)
    seen=set()
    targets=[]
    bad=nops=padding=short=long=0
    p=0
    for raw,b,assembly in rows:
        pc=int(raw,16)
        seen.add(pc)
        assert pc==start+p,(pc,start+p)
        code=bytes.fromhex(b.decode())
        assert code==body[p:p+len(code)]
        p+=len(code)
        if b'(bad)' in assembly or b'.byte' in assembly:bad+=1
        if assembly.startswith(b'nop'):
            nops+=1
            padding+=len(code)
        m=re.match(rb'(call|j[a-z]+|loop[a-z]*)\s+0x([0-9a-f]+)',assembly)
        if m:
            targets.append(int(m[2],16))
            if m[1]!=b'call':
                if len(code)==2:short+=1
                else:long+=1
    assert p==len(body)
    return dict(rows=len(rows),bad=bad,nop_rows=nops,nop_bytes=padding,direct_branches_and_calls=len(targets),
                short_jumps=short,near_jumps=long,unresolved_direct_targets=sum(t not in seen for t in targets))
def inspect(exe,disasm=True):
    exe=Path(exe)
    raw=exe.read_bytes()
    u=lambda off:struct.unpack_from('<I',raw,off)[0]
    h=lambda off:struct.unpack_from('<H',raw,off)[0]
    pe=u(60)
    assert raw[:2]==b'MZ' and raw[pe:pe+4]==b'PE\0\0' and h(pe+4)==0x14c
    opt=pe+24
    assert h(opt)==0x10b
    imagebase=u(opt+28)
    flags=h(opt+70)
    sections={}
    executable=[]
    for i in range(h(pe+6)):
        n,v,r,d,p,c=struct.unpack_from('<8sIIII12xI',raw,opt+h(pe+20)+40*i)
        name=n.rstrip(b'\0').decode()
        sections[name]=dict(virtual=v,rva=r,raw=d,offset=p,relocations=0)
        if c&0x20000000:executable.append(name)
    assert executable==['.text']
    def section(addr):return next(k for k,v in sections.items() if v['rva']<=addr<v['rva']+v['virtual'])
    def offset(addr):
        v=sections[section(addr)]
        return v['offset']+(addr-v['rva'])
    def string(addr):
        p=offset(addr)
        return raw[p:raw.index(0,p)].decode('ascii')
    header=u(opt+60)
    pos=header
    gaps=0
    for s in sorted(sections.values(),key=lambda r:r['offset']):
        if s['raw']:
            assert s['offset']>=pos and not any(raw[pos:s['offset']])
            gaps+=s['offset']-pos
            pos=s['offset']+s['raw']
    assert pos<=len(raw)
    directory=offset(u(opt+96+8))
    libraries={}
    while u(directory+12):
        name=string(u(directory+12)).lower()
        names=[]
        entry=offset(u(directory) or u(directory+16))
        while u(entry):
            v=u(entry)
            names.append(str(v&65535) if v&0x80000000 else string(v+2))
            entry+=4
        libraries[name]=names
        directory+=20
    rel,end=offset(u(opt+96+40)),u(opt+96+44)
    stop=rel+end
    sites=set()
    while rel<stop:
        page,size=u(rel),u(rel+4)
        assert not page%4096 and size>=8 and size%4==0 and rel+size<=stop
        for val, in struct.iter_unpack('<H',raw[rel+8:rel+size]):
            if not val:continue
            addr=page+(val&4095)
            assert val>>12==3 and addr not in sites
            sites.add(addr)
            sections[section(addr)]['relocations']+=1
        rel+=size
    assert rel==stop
    text=sections['.text']
    assert text['virtual']<=text['raw']
    start=text['offset']
    code=raw[start:start+text['virtual']]
    stats=dict(file_bytes=len(raw),sha256=digest(raw),timestamp=u(pe+8),text_bytes=len(code),text_sha256=digest(code),
               text_on_disk=text['raw'],headers=header,gap_bytes=gaps,trailing=len(raw)-pos,sections=sections,relocation_bytes=end,
               fixups_in_text=text['relocations'],fixups_elsewhere=len(sites)-text['relocations'],
               imports=sum(map(len,libraries.values())),dlls=len(libraries),libraries=libraries,
               aslr=bool(flags&64),nx=bool(flags&256),image_bytes=u(opt+56))
    if disasm:stats['disassembly']=sweep(exe,code,imagebase+text['rva'])
    return stats
def measure(exe):
    stats=inspect(exe)
    before=exe.parent/'symbols.exe'
    if before.is_file() and exe.name=='chocolate-e1.exe':
        full=inspect(before,False)
        assert full['text_sha256']==stats['text_sha256']
        stats['before_strip_bytes']=full['file_bytes']
    return stats
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('files',type=Path,nargs='+')
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    data={}
    for path in a.files:
        s=measure(path)
        d=s['disassembly']
        label=path.parent.name+'/'+path.name
        data[label]=s
        print(f"{label:34s} {s['text_bytes']:7d} text  {d['rows']:6d} rows  {s['file_bytes']:9d} EXE  "
              f"{s['fixups_in_text']:6d}/{s['fixups_elsewhere']:6d} relocations  {s['dlls']:2d}/{s['imports']:3d} DLLs/imports  "
              f"{d['bad']} undecoded, {d['unresolved_direct_targets']} off-boundary transfers")
    if a.out:a.out.write_text(json.dumps(data,indent=2)+'\n')
