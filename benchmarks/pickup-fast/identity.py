"""Confirm the validation, trace, replay and timing programs measure the same code."""
from build import out,inspect,data,hashlib,json,struct,re,Path
def sha(b):return hashlib.sha256(b).hexdigest()
m=json.loads(Path('variants.json').read_text())
sigs={}
games={}
for p in ('capture','trace','validate','bench'):
    inspect(p)
    image=Path(p+'.exe').read_bytes()
    syms={name:int(va,16) for va,name in re.findall(r'^([0-9a-f]+)\s+[Tt]\s+(\S+)',out('nm.exe',p+'.exe'),re.M)}
    opt=struct.unpack_from('<I',image,60)[0]+24
    sections=[]
    for i in range(struct.unpack_from('<H',image,opt-18)[0]):
        sec,size,adr,ds,off=struct.unpack_from('<8sIIII',image,opt+224+i*40)
        sections.append((adr+0x300000,off,size))
    def at(va,n):
        for start,off,size in sections:
            if start<=va and va+n<=start+size:return image[va-start+off:va-start+off+n]
        raise ValueError(va)
    def target(va,op):
        code=at(va,5)
        assert code[0]==op
        return va+5+struct.unpack_from('<i',code,1)[0]
    bridge=syms['@ms_sound@4']
    assert at(bridge,2)==bytes.fromhex('89c8') and target(bridge+2,0xe9)==0x4031f5
    sig={'astra':sha(at(0x4022d3,422)),'sound':sha(at(0x4031f5,44)),'table':sha(at(0x400290,104))}
    for name,x in m.items():
        addr=x['va']
        code=at(addr,x['code_object_bytes'])
        entry=syms[x['entry']]
        if name.startswith('msvc_'):
            # Only the relative distance to the sound adapter varies between harnesses.
            offsets=[i for i,v in enumerate(code[:-4]) if v==0xe8 and target(addr+i,0xe8)==bridge]
            assert len(offsets)==1
            i=offsets[0]+1
            code=code[:i]+bytes(4)+code[i+4:]
        if not x['native']:
            a=syms['_adapt_'+name]
            assert at(a,3)==bytes.fromhex('6089f1') and target(a+3,0xe8)==entry and at(a+8,2)==bytes.fromhex('61c3')
        sig[name]=sha(code)
    sigs[p]=sig
    games[p+'.exe']=sha(image)
assert all(a==sigs['bench'] for a in sigs.values())
games['DOOM.exe']=sha(data)
games['commands.dat']=sha(Path('commands.dat').read_bytes())
previous=Path('../../benchmarks/pickup/identity.json')
if previous.exists():
    old=json.loads(previous.read_text())
    assert all(v==sigs['bench'][k] for k,v in old['shared_kernel_digests'].items())
    assert games['commands.dat']==old['files']['commands.dat']
    assert games['DOOM.exe']==old['files']['DOOM.exe']
    print('Same original, pickup data, sound, eight compiler routines and replay inputs as the prior benchmark.')
Path('identity.json').write_text(json.dumps(dict(files=games,shared_kernel_digests=sigs['bench']),indent=2)+'\n')
print('All four harnesses match, including both resolved MSVC sound-call destinations.')
