"""Build the local benchmark, never writes to Inference DOOM. Windows x86."""
from pathlib import Path
import manual
import json,struct,subprocess as sp,sys,os,shutil,hashlib,re
root=Path(__file__).resolve().parent
os.chdir(root)
os.environ.update(PATH=r'C:\msys64\mingw32\bin;'+os.environ['PATH'],LC_ALL='C',SOURCE_DATE_EPOCH='1735689600')
data=Path('../DOOM.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='b3969025f150091e413fc71b49a7397fb8f1572274f7acf1401bc212fb0cc807'
assert data[0x2120:0x2125]==bytes.fromhex('e8aef5ffff')
assert 0x3f90+5+struct.unpack_from('<i',data,0x3f91)[0]-0x400==0x2fa9
assert data[0x16d3:0x1879]==b''.join(bytes.fromhex(row.split('#')[0]) for row in Path('../../native/text/08-pickups.hex').read_text().split('# @pickup\n')[1].splitlines())
assert data[0x25f5:0x2621]==b''.join(bytes.fromhex(row.split('#')[0]) for row in Path('../../native/text/14-audio.hex').read_text().split('# @mix\n')[0].splitlines())
assert data[0x290:0x2f8]==b''.join(bytes.fromhex(row.split('#')[0]) for row in Path('../../native/items.hex').read_text().splitlines())[:104]
# Identify the few exact properties of the fixed release table used by the
# experiment. Reject table drift before copying any proposed instructions.
rows=list(struct.iter_unpack('<HBB',data[0x290:0x2f4]))
assert len(rows)==len(set(t for t,a,n in rows))==25
assert rows[24][1:]==(0,0)
assert [a for t,a,n in rows[10:14]]==[1,1,0,2]
for i,(_,a,n) in enumerate(rows[14:24],14):
    assert bool(a&8)==(a==10 or i==20)
for a in data[0x2f4:0x2f8]:assert bool(a&8)==(a==10)
tools=Path(r'C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools')
msvc=sorted(tools.glob('MSVC/*/bin/Hostx64/x86/cl.exe'))[-1]
clang=tools/'Llvm/x64/bin/clang.exe'
cc='gcc.exe'
def run(*cmd):
    sp.run(cmd,check=True)
def out(*cmd):
    return sp.check_output(cmd).decode(errors='replace')
def write(name,data):
    file=Path(name)
    if not file.exists() or file.read_text()!=data:file.write_text(data,encoding='ascii')
flags='-std=gnu11 -march=i686 -msse2 -ffp-contract=off -fwrapv -fno-strict-aliasing -ffreestanding -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-stack-protector'.split()
gflags=flags+' -mfpmath=sse -mpreferred-stack-boundary=2 -mincoming-stack-boundary=2'.split()
variants=[
    ('gcc_sz',cc,[*gflags,'-Oz']),
    ('gcc_sp',cc,[*gflags,'-O3']),
    ('clang_sz',clang,['--target=i686-windows-msvc',*flags,'-mstack-alignment=4','-Oz']),
    ('clang_sp',clang,['--target=i686-windows-msvc',*flags,'-mstack-alignment=4','-O3']),
    ('msvc_sz',msvc,'/O1 /arch:SSE2 /fp:precise /Gy- /Zl /GS- /std:c11 /TC'.split()),
    ('msvc_sp',msvc,'/O2 /arch:SSE2 /fp:precise /Gy- /Zl /GS- /std:c11 /TC'.split())]
esi_flags=[*gflags,'-DESI_INPUT','-fcall-saved-eax','-fcall-saved-ecx','-fcall-saved-edx','-fomit-frame-pointer','-mtune=znver4']
extra_variants=[('esi_sz',cc,[*esi_flags,'-Oz']),('esi_sp',cc,[*esi_flags,'-O3'])]
def prep(mode):
    manifest={}
    for i,(name,tool,opts) in enumerate(variants+extra_variants,1):
        initial=f'{name}.obj'
        final=f'{name}.o'
        if tool==msvc:
            run(tool,'/nologo',*opts,'/DENTRY='+name,'/c','pickup.c','/Fo'+initial)
        else: run(tool,*opts,'-DENTRY='+name,'-c','pickup.c','-o',initial)
        table=out('objdump','-h',initial)
        texts=re.findall(r'^\s*\d+ (\.text\S*)\s+([0-9a-fA-F]+)\s+',table,re.M)
        assert len(texts)==1,(name,table)
        text,n=texts[0]
        assert not re.search(r'^\s*\d+ \.(?:r?data|bss)(?:\$\S*)?\s+0*[1-9a-fA-F]',table.replace('.rdata$zzz','.gccmeta'),re.M),table
        sec='.k%02d'%i
        run('objcopy','--strip-debug','--remove-section','.llvm_addrsig','--remove-section','.drectve','--remove-section','.chks64','--rename-section',text+'='+sec,initial,final)
        syms=out('nm',final)
        native=name.startswith('esi_')
        entry='_'+name if native else '@'+name+'@4'
        assert all(k in syms for k in [entry,' U _arena',' U '+('@ms_sound@4' if tool==msvc else '_engine_sound')]),syms
        def relocs(obj):return [s for s in out('objdump','-r',obj).splitlines() if re.search(r'\b(dir32|DISP32)\s+',s) and '_arena' in s or 'sound' in s]
        assert relocs(initial)==relocs(final)
        manifest[name]={'flags':opts,'section':sec,'entry':entry,'native':native,'code_object_bytes':int(n,16),'va':0x420000+0x10000*(i-1)}
    manifest.update(manual.prep(mode))
    write('variants.json',json.dumps(manifest,indent=2)+'\n')
    run(cc,'-c','slots.S','-o','slots.o')
    # Every C entry accepts ESI and must restore all GPRs just like @pickup.
    # GCC & Clang pass the sound pointer in EAX. MSVC fastcall needs a bridge.
    asm=['.text','.globl @ms_sound@4','@ms_sound@4:','movl %ecx,%eax','jmp _engine_sound',
        '.globl _empty','_empty:','ret']
    lines=['extern void empty(void);']
    table=[]
    names=['astra',*manifest,'blank']
    for i,n in enumerate(names):
        adapt=n in manifest and not manifest[n]['native']
        if adapt:
            asm.extend(['.p2align 6','.globl _adapt_'+n,'_adapt_'+n+':',
                        'pushal','movl %esi,%ecx','call @'+n+'@4','popal','ret'])
            lines+=['extern void adapt_'+n+'(void);',
                    'extern void body_'+n+'(void) __asm__("@'+n+'@4");']
            target='adapt_'+n
            real='body_'+n
        elif n in manifest:
            target=real=n
            lines.append('extern void '+n+'(void);')
        else:
            target=real='original' if n=='astra' else 'empty'
        lines+=['extern void batch_'+n+'(Thing **,unsigned);']
        direct='batch_'+n
        batches=[(direct,'%esi','_'+target)]
        if adapt:
            direct='direct_'+n
            lines.append('extern void '+direct+'(Thing **,unsigned);')
            batches.append((direct,'%ecx','@'+n+'@4'))
        for symbol,reg,dest in batches:
            asm.extend(['.p2align 6','.globl _'+symbol,'_'+symbol+':',
                'pushl %ebx','pushl %esi','pushl %edi','movl 16(%esp),%ebx','movl 20(%esp),%edi','leal (%ebx,%edi,4),%edi',
                '.p2align 4','1:','movl (%ebx),'+reg,'addl $4,%ebx','call '+dest,
                'cmpl %edi,%ebx','jb 1b','popl %edi','popl %esi','popl %ebx','ret'])
        table.append('{"'+n+'",'+target+',batch_'+n+','+real+','+(target if adapt else 'NULL')+','+direct+'}')
    lines+=['#define VCOUNT '+str(len(names)-1),'#define NADAPT '+str(len(variants)),'static const Version versions[]={',',\n'.join(table),'};']
    write('versions.h','\n'.join(lines)+'\n')
    write('drivers.S','\n'.join(asm)+'\n')
    run(cc,'-c','drivers.S','-o','drivers.o')
def build(name):
    replay=name=='capture'
    image='replay.o' if replay else 'game.o'
    run(cc,'-c',*(['-DREPLAY'] if replay else []),'game.S','-o',image)
    manifest=json.loads(Path('variants.json').read_text())
    sections={'.gtab':0x400000,'.gtext':0x401000,'.gwork':0x500000,'.gdata':0xa00000,'.gfix':0x380000 if replay else 0x3c0000}
    sections.update({m['section']:m['va'] for m in manifest.values() if 'hand' not in m})
    sections['.hand']=manual.start
    sections['.reloc']=0x01226000 if replay else 0xaa0000
    args=['-Wl,--section-start,'+k+'='+hex(v) for k,v in sections.items()]
    extra=[]
    if name=='trace':
        run(cc,'-c','step.S','-o','step.o')
        extra=['step.o']
    if name=='validate':
        run(cc,'-c','registers.S','-o','registers.o')
        extra=['registers.o']
    source='mechanism.c' if name=='bench' and 'eager_jump' in manifest else name+'.c'
    link=[cc,'-O2',*gflags,'-Wall','-Wextra','-Wno-unused-function','-Wno-unused-const-variable',source,image,'drivers.o',*extra,
        'slots.o',*[n+'.o' for n,m in manifest.items() if 'hand' not in m],
        '-Wl,--image-base,0x300000,--dynamicbase,--nxcompat,--no-insert-timestamp',*args,
        '-Wl,--strip-debug','-o',name+'.exe','-lsetupapi','-lpdh',*(['-lbcrypt'] if replay else [])]
    run(*link)
    # PE images have to be virtually contiguous. Keep deliberate address
    # gaps as uninitialised, non-executable sections in the test program.
    gaps=[]
    fill=[]
    prev=0x301000
    for size,va in re.findall(r'^\s*\d+ \S+\s+([0-9a-f]+)\s+([0-9a-f]+)\s+',out('objdump.exe','-h',name+'.exe'),re.M):
        end=int(va,16)
        if end>prev:
            field='.pad'+str(len(gaps))
            fill.extend(['.section '+field+',"bw"', '.space '+str(end-prev)])
            gaps.append('-Wl,--section-start,'+field+'='+hex(prev))
        prev=(end+int(size,16)+4095)&~4095
    if gaps:
        write('padding.S','\n'.join(fill)+'\n')
        run(*link,'padding.S',*gaps)
    relocate(name)
    inspect(name)
def relocate(name):
    # Leave the executable code untouched. Combine the original game's
    # HIGHLOW data and code records with the compiler's records for this PE.
    p=Path(name+'.exe')
    raw=bytearray(p.read_bytes())
    pe=struct.unpack_from('<I',raw,60)[0]
    opt=pe+24
    sections={}
    for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
        sec,sz,adr,ds,offset=struct.unpack_from('<8sIIII',raw,opt+224+i*40)
        sections[sec.strip(b'\0').decode()]=(adr,offset,sz)
    d=opt+96+5*8
    rva,n=struct.unpack_from('<II',raw,d)
    assert rva==sections['.reloc'][0]
    blocks={}
    def records(source,pos,count,game):
        end=pos+count
        while pos<end:
            page,length=struct.unpack_from('<II',source,pos)
            assert length>=8 and length%4==0 and pos+length<=end
            for word, in struct.iter_unpack('<H',source[pos+8:pos+length]):
                if not word:continue
                assert word>>12==3
                va=page+(word&4095)+0x400000
                if game and name!='capture' and not (0x4022d3<=va<0x402479 or 0x4031f5<=va<0x403221 or 0xa00000<=va<0xa00214):continue
                a=page+(0x100000 if game else 0)
                group=blocks.setdefault(a,set())
                assert word not in group
                group.add(word)
            pos+=length
    records(raw,sections['.reloc'][1],n,False)
    records(data,0x831e00,0x1a1a4,True)
    manual.insert(raw,sections,json.loads(Path('variants.json').read_text()),blocks)
    merged=bytearray()
    for a,entries in sorted(blocks.items()):
        slots=sorted(entries)+[0]*(len(entries)%2)
        merged.extend(struct.pack('<II'+'H'*len(slots),a,8+2*len(slots),*slots))
    newva,off,length=sections['.gfix']
    assert len(merged)<=length
    raw[off:off+len(merged)]=merged
    struct.pack_into('<II',raw,d,newva,len(merged))
    struct.pack_into('<I',raw,opt+64,0)
    p.write_bytes(raw)
def inspect(name):
    exe=name+'.exe'
    raw=Path(exe).read_bytes()
    pe=struct.unpack_from('<I',raw,60)[0]
    opt=pe+24
    base=struct.unpack_from('<I',raw,opt+28)[0]
    assert base==0x300000
    secs={}
    for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
        sec,size,adr,ds,offset=struct.unpack_from('<8sIIII',raw,opt+224+i*40)
        secs[sec.strip(b'\0').decode()]=(base+adr,raw[offset:offset+size])
    def get(k):return secs[k][1]
    assert secs['.gtext'][0]==0x401000 and secs['.gdata'][0]==0xa00000 and secs['.gwork'][0]==0x500000 and secs['.gtab'][0]==0x400000
    assert get('.gtext')[0x12d3:0x1479]==data[0x16d3:0x1879] and get('.gtext')[0x21f5:0x2221]==data[0x25f5:0x2621]
    assert get('.gtab')==data[:1024]
    if name=='capture':
        diff=[i for i,(a,b) in enumerate(zip(get('.gtext'),data[0x400:0x4140])) if a!=b]
        assert diff and min(diff)>=0x1d21 and max(diff)<0x1d25,diff
        assert get('.gdata')==data[0x4a00:0x829e00]
    for key,q in json.loads(Path('variants.json').read_text()).items():
        if 'hand' in q:
            va,rel,d=manual.candidates(q['hand'])[key]
            assert secs['.hand'][0]==manual.start and get('.hand')[va-manual.start:va-manual.start+len(d)]==d
        else:assert secs[q['section']][0]==q['va']
    print(exe,'verified PE layout, source bytes and addresses',flush=True)
if __name__=='__main__':
    for k in (sys.argv[1:] or ['prep','capture']):
        if k=='prep':prep('final')
        elif k.startswith('prep-'):prep(k[5:])
        else:build(k)
