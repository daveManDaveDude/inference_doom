# SPDX-License-Identifier: GPL-2.0-or-later
"""Prepare one local E1 resource. No data is downloaded or redistributed."""
from pathlib import Path
from struct import pack,unpack_from,iter_unpack
import hashlib,re,collections,sys
WAD_HASH='1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771'
def score(m):
    # MUS event groups are timed in 1/140s. Store delta time and a short MIDI message.
    assert m[:4]==b'MUS\x1a'
    data=iter(m[unpack_from('<H',m,6)[0]:])
    vel=[100]*16
    ctrls=[0,0,1,7,10,11,91,93,64,67,120,123,126,127,121]
    out=bytearray()
    delay=0
    for b in data:
        kind,ch=(b>>4)&7,b&15
        if kind==6:
            out+=pack('<HBBB',delay,0,0,0)
            return out
        ch=9 if ch==15 else ch+(ch>=9)
        x=next(data)
        if kind==0: msg=(0x80+ch,x,0)
        elif kind==1:
            if x&128: vel[ch]=next(data)
            msg=(0x90+ch,x&127,vel[ch])
        elif kind==2: msg=(0xe0+ch,(x&1)*64,x>>1)
        elif kind==3: msg=(0xb0+ch,ctrls[x],0)
        elif kind==4:
            y=next(data)&127
            if x==3: y=y*2//5
            msg=(0xb0+ch,ctrls[x],y) if x else (0xc0+ch,y,0)
        else: raise ValueError('unexpected event')
        out+=pack('<HBBB',delay,*msg)
        delay=0
        if b&128:
            while True:
                x=next(data)
                delay=delay*128+(x&127)
                if x<128: break
    raise ValueError('missing end')
def icon(w):
    # 32-bit Windows icon from the supplied player's face.
    raw=w['STFST00']
    width,height=unpack_from('<HH',raw)
    pixels=bytearray(32*32*4)
    for x in range(width):
        i=unpack_from('<I',raw,8+4*x)[0]
        while raw[i]!=255:
            y,count=raw[i:i+2]
            for k in range(count):
                color=raw[i+3+k]
                at=((31-(32-height)//2-y-k)*32+x+(32-width)//2)*4
                pixels[at:at+4]=w['PLAYPAL'][color*3:color*3+3][::-1]+b'\xff'
            i+=4+count
    mask=bytes(sum((pixels[(j*8+k)*4+3]==0)<<(7-k) for k in range(8)) for j in range(128))
    bmp=pack('<IIIHHIIIIII',40,32,64,1,32,0,len(pixels),0,0,0,0)+pixels+mask
    return pack('<HHHBBBBHHII',0,1,1,32,32,0,0,1,32,len(bmp),22)+bmp
def prepare(file,work,source,prepared=False,geometry=False):
    data=Path(file).read_bytes()
    assert hashlib.sha256(data).hexdigest()==WAD_HASH,'Please supply DOOM Shareware 1.9'
    count,offset=unpack_from('<II',data,4)
    lumps=[(n.rstrip(b'\0').decode(),data[p:p+k]) for p,k,n in iter_unpack('<II8s',data[offset:offset+16*count])]
    w=dict(lumps)
    names=[n for n,_ in lumps]
    specials=set()
    things=set()
    sectors=set()
    for level in range(1,10):
        start=names.index('E1M%d'%level)
        strip=[]
        for rec in iter_unpack('<5h',lumps[start+1][1]):
            kind=rec[3]
            if kind in (2,3,4,11) or rec[4]&16: continue
            things.add(kind)
            strip.append(pack('<5h',*rec))
        lumps[start+1]=('THINGS',b''.join(strip))
        specials.update(r[3] for r in iter_unpack('<7h',lumps[start+2][1]))
        secs=lumps[start+8][1]
        sectors.update(r[4] for r in iter_unpack('<hh16shhh',secs))
        assert len(lumps[start+9][1])*8 >= (len(secs)//26)**2
    kept=[]
    for index,(name,raw) in enumerate(lumps):
        if name.startswith(('DP','DEMO','HELP','WIP1','WIP2','WIP3','WIP4','WIBP','WILV1','WILV2','AMMNUM','D_INTRO')):
            continue
        if name in ('TITLEPIC','ENDOOM','GENMIDI','DMXGUS','WIMSTT','WIFRGS','WIMSTAR','WIOSTF','WIKILRS','WIVCTMS','WISUCKS'): continue
        if name.startswith('M_') and name not in ('M_PAUSE','M_DOOM','M_SKULL1','M_SKULL2'): continue
        if name.startswith('D_'): raw=score(raw)
        if name.startswith('DS') and index<names.index('S_START'):
            fmt,rate,n=unpack_from('<HHI',raw)
            assert fmt==3 and rate in (11025,22050) and n<=len(raw)-8,(name,fmt,rate,n)
            raw=raw[8+16:8+n-16:rate//11025]
        kept.append((name,raw))
    if prepared:
        from prepared import fixed_assets
        image=fixed_assets(kept,work,source,geometry)
    names=[k for k,_ in kept]
    positions={n:i for i,n in enumerate(names)}
    # Stable numbers, packed bytes, and no file or add-on loader.
    header=bytearray()
    blob=bytearray()
    for name,raw in kept:
        header+=pack('<II8s',16*len(kept)+len(blob),len(raw),name.encode())
        blob+=raw
    if not prepared:image=header+blob
    (work/'episode.bin').write_bytes(image)
    (work/'face.ico').write_bytes(icon(w))
    (work/'game.rc').write_text('1 ICON "face.ico"\n2 RCDATA "episode.bin"\n')
    snd=(source/'doom/sounds.c').read_text()
    sfx=re.findall(r'^\s*SOUND(?:_LINK)?\("([^"]+)"',snd,re.M)
    assert len(sfx)>100 and sfx[1]=='pistol'
    lines=['// Generated from the local WAD by pack.py.',f'#define LUMP_COUNT {len(kept)}']
    for k,v in positions.items():
        if re.fullmatch('[A-Za-z_0-9]+',k):lines.append(f'#define L_{k} {v}')
    def table(t,k,vals):
        lines.append('static const '+t+' '+k+'[] = {'+','.join(map(str,vals))+'};')
    table('unsigned short','sfx_index',[positions.get('DS'+k.upper(),0) for k in sfx])
    table('unsigned short','music_index',[0]+[positions[f'D_E1M{i}'] for i in range(1,10)]+[positions['D_INTER'],positions['D_VICTOR']])
    table('unsigned short','anim_index',[positions['WIA0%02d00'%i] for i in range(10)])
    table('unsigned short','font_index',[positions.get('STCFN%03d'%i,0) for i in range(33,96)])
    for p in ['WILV0','WINUM']:
        assert all(positions[p+str(i)]==positions[p+'0']+i for i in range(9 if p=='WILV0' else 10))
    (work/'indexes.h').write_text('\n'.join(lines)+'\n')
    print('Episode resource:',len(image),'bytes in',len(kept),'records; single-player actor types:',len(things))
    return things,specials,sectors
if __name__=='__main__':
    t=Path('work')
    t.mkdir(exist_ok=True)
    print(prepare(sys.argv[1] if len(sys.argv)>1 else '../../third_party/doom_shareware/doom1.wad',t,Path('upstream/src')))
