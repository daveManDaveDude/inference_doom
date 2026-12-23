"""Audit the measured routines including entry and sound boundaries."""
import re,struct,csv,json,collections
from pathlib import Path
from build import out,inspect,data,manual
exe='bench.exe'
inspect('bench')
raw=Path(exe).read_bytes()
pe=struct.unpack_from('<I',raw,60)[0]
opt=pe+24
base=struct.unpack_from('<I',raw,opt+28)[0]
sections={}
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    name,size,adr,dsize,offset=struct.unpack_from('<8sIIII',raw,opt+224+i*40)
    sections[name.strip(b'\0').decode()]=(base+adr,offset,size)
def contents(x,n):
    for start,off,size in sections.values():
        if start<=x and x+n<=start+size:return raw[x-start+off:x-start+off+n]
    raise ValueError((x,n))
fix,ln=struct.unpack_from('<II',raw,opt+96+5*8)
records=contents(base+fix,ln)
reloc=set()
pos=0
while pos<ln:
    page,length=struct.unpack_from('<II',records,pos)
    for val, in struct.iter_unpack('<H',records[pos+8:pos+length]):
        if not val:continue
        assert val>>12==3
        address=base+page+(val&4095)
        assert address not in reloc
        reloc.add(address)
    pos+=length
symbols={name:int(va,16) for va,name in re.findall(r'^([0-9a-f]+)\s+[Tt]\s+(\S+)',out('nm.exe',exe),re.M)}
def read_code(x,n):
    text=out('objdump.exe','-d','-M','intel','--insn-width=16','-z','--start-address='+hex(x),'--stop-address='+hex(x+n),exe)
    seq={}
    a=x
    for addr,hexstring,op,operand in re.findall(r'^\s*([0-9a-f]+):\t([0-9a-f ]+)\t(\S+)([^\n]*)',text,re.M):
        assert int(addr,16)==a
        b=bytes.fromhex(hexstring)
        assert contents(a,len(b))==b and op!='(bad)'
        seq[a]=(a+len(b),op,operand.strip())
        a+=len(b)
    assert a==x+n,(hex(a),hex(x+n))
    return seq
def branch_target(t):return int(t.split()[0],16)
sound=symbols['_engine_sound']
bridge=symbols['@ms_sound@4']
assert sound==0x4031f5
assert len(read_code(sound,44))==15
assert len(read_code(bridge,7))==2
assert branch_target(read_code(bridge,7)[bridge+2][2])==sound
def inspect_code(name,addr,n,entry,hand=None):
    code=read_code(addr,n)
    exits=set()
    live=set()
    todo=[entry]
    while todo:
        pc=todo.pop()
        if pc in live:continue
        assert pc in code,(hex(pc),name)
        live.add(pc)
        following,op,arg=code[pc]
        if op.startswith('j') or op=='call':
            target=branch_target(arg)
            if target in code:todo.append(target)
            else:
                assert op=='call' and target==(bridge if name.startswith('msvc') else sound),(name,hex(pc),hex(target))
                exits.add(target)
        if op not in ('jmp','ret'):todo.append(following)
    assert len(exits)==1
    end=max(code[a][0] for a in live)
    assert all(code[pc][1] in ('nop','lea','cs','int3','xchg','data16') for pc in set(code)-live),[code[pc] for pc in set(code)-live]
    # The first data-dependent branch skips everything but the epilogue.
    pc=entry
    miss=conditional=0
    while True:
        miss+=1
        following,op,arg=code[pc]
        if op=='ret':break
        if op in ('ja','jbe'):
            assert '0xa00070' in code[last][2] and code[last][1] in ('comiss','ucomiss')
            conditional+=1
            if op=='ja':following=branch_target(arg)
            else:assert hand and code[following][1] in ('ret','popa')
        else:assert not op.startswith('j') and op!='call'
        last,pc=pc,following
    assert conditional==1
    glue=0 if name=='astra' or name.startswith('esi_') or hand else 10
    sound_glue=7 if name.startswith('msvc') else 0
    if glue:
        wrapper=read_code(symbols['_adapt_'+name],glue)
        assert len(wrapper)==5 and branch_target(list(wrapper.values())[2][2])==entry
    pad=n-(end-addr)
    fields=sum(addr<=r<addr+n for r in reloc)
    if hand:
        assert n<=422 and len(live)==len(code) and not pad and addr==entry
        expected=set(hand['fixups'])
        actual={a-addr for a in reloc if addr<=a<addr+n}
        assert actual==expected and len(expected)==(9 if name.startswith(('eager_','defer_')) else 8)
        # Every absolute address in these routines is at the end of its
        # instruction. Verify its encoding and HIGHLOW record independently.
        needed=set()
        for pc,(end_pc,op,arg) in code.items():
            for val in re.findall(r'0x(?:[45a][0-9a-f]{5})(?![0-9a-f])',arg):
                assert contents(end_pc-4,4)==struct.pack('<I',int(val,16)),(op,arg)
                needed.add(end_pc-4-addr)
        assert needed==actual
    if hand or name in ('astra','esi_sp','esi_sz'):
        disasm=out('objdump.exe','-d','-M','intel','--insn-width=12','-z','--start-address='+hex(addr),'--stop-address='+hex(end),exe)
        Path(name+'.disasm.txt').write_text(disasm.replace('\r','').strip()+'\n')
    info=dict(name=name,object_bytes=n,end_padding=pad,body_bytes=end-addr,
        internal_padding=sum(code[a][0]-a for a in set(code)-live if a<end),
        entry_adapter_bytes=glue,sound_bridge_bytes=sound_glue,
        game_bytes=end-addr+glue+sound_glue,static_body=len(live),
        static_game=len(live)+(5 if glue else 0)+(2 if sound_glue else 0),
        body_fixups=fields,miss_body=miss,miss_game=miss+(5 if glue else 0))
    print(name,info['body_bytes'],info['game_bytes'],info['static_game'],info['body_fixups'],info['miss_game'])
    return info
assert contents(0x4022d3,422)==data[0x16d3:0x1879]
assert contents(sound,44)==data[0x25f5:0x2621]
assert contents(0x400290,104)==data[0x290:0x2f8]
print('Body bytes, game bytes, reachable instructions, base fixups, instructions on distance miss')
rows=[inspect_code('astra',0x4022d3,422,symbols['_original'])]
for name,m in json.loads(Path('variants.json').read_text()).items():
    h=m if 'hand' in m else None
    assert sections[m['section']][0]==(manual.start if h else m['va'])
    rows.append(inspect_code(name,m['va'],m['code_object_bytes'],symbols[m['entry']],h))
with open('sizes.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with open('instructions.csv') as f:
    trace=list(csv.DictReader(f))
for s in rows:
    seen=[r for r in trace if r['name']==s['name'] and r['group']=='far']
    assert len(seen)==160 and all(int(r['instructions'])==s['miss_game'] for r in seen)
print('First branch path agrees with native single stepping in all cases.')
