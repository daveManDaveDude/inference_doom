# SPDX-License-Identifier: GPL-2.0-or-later
"""Prepare fixed E1 lookups from Doom 1.9 for the MinGW size build.
Adapted 23 Dec 2026 from Chocolate Doom r_data.c/r_things.c and p_setup.c.
The direct-column and composite cases intentionally follow those sources.
"""
from struct import pack,unpack_from,iter_unpack,pack_into
from pathlib import Path
import re,json
def name(s):return s.split(b'\0')[0].decode('ascii').upper()
def integer(d,i=0):return unpack_from('<I',d,i)[0]
def fixed_assets(kept,work,src,geometry=False):
    data=dict(kept)
    names=[k for k,_ in kept]
    index={k:i for i,k in enumerate(names)}
    lines=['// Derived from the pinned local shareware input by prepared.py.']
    def define(k,v): lines.append(f'#define {k} {v}')
    def add(k,v):
        assert k not in index
        index[k]=len(kept)
        kept.append((k,v))
    def array(k,values,typ='unsigned short'):
        lines.append('static const '+typ+' '+k+'[] = {'+','.join(str(x) for x in values)+'};')
    pats=data['PNAMES']
    patches=[name(pats[i:i+8]) for i in range(4,4+integer(pats)*8,8)]
    tex=data['TEXTURE1']
    records=[]
    lookup={}
    for j in range(integer(tex)):
        off=integer(tex,4+4*j)
        nm,width,height,count=unpack_from('<8s4xhh4xh',tex,off)
        lookup.setdefault(name(nm),j)
        records.append((name(nm),width,height,[unpack_from('<hhh',tex,off+22+i*10) for i in range(count)]))
    lookup['-']=0
    first=index['F_START']+1
    flats={k:i-first for i,k in enumerate(names) if first<=i<index['F_END']}
    define('E1_SKY',lookup['SKY1'])
    define('E1_SKYFLAT',flats['F_SKY1'])
    define('E1_TEXTURES',len(records))
    define('E1_FLATS',index['F_END']-first)
    used={lookup['SKY1'],0}
    # Keep all order-sensitive map arrays. Replace texture names with numeric
    # indices only once, and prefilter the level's actor ids at preparation time.
    def short_name(s):
        t=lookup[name(s)]
        used.add(t)
        return t
    for i,(k,r) in enumerate(kept):
        if k in ('PNAMES','TEXTURE1'): kept[i]=(k,b'')
        if k=='SIDEDEFS':
            kept[i]=(k,b''.join(pack('<6h',x,y,short_name(upper),short_name(lower),short_name(mid),sec)
                for x,y,upper,lower,mid,sec in iter_unpack('<hh8s8s8sh',r)))
        if k=='SECTORS':
            kept[i]=(k,b''.join(pack('<7h',lo,hi,flats[name(f)],flats[name(c)],light,kind,tag)
                for lo,hi,f,c,light,kind,tag in iter_unpack('<hh8s8shhh',r)))
    levels=[]
    if geometry:
        from geometry import freeze
        levels=[freeze(kept,index[f'E1M{i}']) for i in range(1,10)]
    pswitch=(src/'doom/p_switch.c').read_text()
    switch_ids=[]
    for a,b in re.findall(r'\{"(\w+)",\s*"(\w+)",\s*1\}',pswitch):
        if lookup[a] in used or lookup[b] in used:
            used.update([lookup[a],lookup[b]])
            switch_ids.extend([lookup[a],lookup[b]])
    assert switch_ids
    array('e1_switches',switch_ids)
    specs=(src/'doom/p_spec.c').read_text()
    anim=[]
    for wall,hi,lo,rate in re.findall(r'\{(true|false),\s*"(\w+)",\s*"(\w+)",\s*(\d+)\}',specs):
        tiles=lookup if wall=='true' else flats
        if lo not in tiles:continue
        count=tiles[hi]-tiles[lo]+1
        assert count>=2
        if wall=='true':
            used.update(range(tiles[lo],tiles[hi]+1))
        anim.append('{%s,%d,%d,%d,%d}'%(wall,tiles[hi],tiles[lo],count,int(rate)))
    assert anim
    define('E1_ANIMATIONS','{'+','.join(anim)+'}')
    # Single-patch columns point three bytes into a Doom post. Multi-patch
    # columns are composited just as R_GenerateComposite would on first use.
    meta=bytearray()
    columns=[]
    composites=bytearray()
    used_patches=set()
    for number,(nm,w,h,parts) in enumerate(records):
        mask=(1<<(w.bit_length()-1))-1
        meta.extend(pack('<HHi',len(columns),mask,h<<16))
        if number not in used:continue
        pieces=[[] for _ in range(w)]
        for x0,y0,tid in parts:
            k=patches[tid]
            patch=data[k]
            pw=unpack_from('<h',patch,0)[0]
            for x in range(max(x0,0),min(w,x0+pw)):
                pos=integer(patch,8+(x-x0)*4)
                pieces[x].append((k,y0,pos))
        had_composite=False
        for parts in pieces:
            assert parts,nm
            if len(parts)==1:
                k,y,pos=parts[0]
                used_patches.add(k)
                columns.append((index[k],pos+3))
            else:
                had_composite=True
                col=bytearray(h)
                for k,y,j in parts:
                    srcpatch=data[k]
                    while srcpatch[j]!=255:
                        top=srcpatch[j]+y
                        length=srcpatch[j+1]
                        j+=3
                        count=length
                        if top<0:count+=top;top=0
                        count=min(h-top,count)
                        if count>0: col[top:top+count]=srcpatch[j:j+count]
                        j+=length+1
                columns.append((-1,len(composites)))
                composites.extend(col)
        if had_composite:composites.extend(bytes(128))
    for i in range(index['P_START']+1,index['P_END']):
        if names[i] not in used_patches:kept[i]=(names[i],b'')
    add('E1COMP',composites)
    add('E1TEX',meta)
    add('E1COLS',bytes(len(columns)*4))
    # R_InitSpriteDefs, offline. For pairs such as TROOA2A8 the second is flipped.
    spr=(src/'doom/info.c').read_text().split('const char *sprnames[] = {')[1].split('};')[0]
    families=re.findall(r'"(\w{4})"',spr)
    start=index['S_START']+1
    sprites=names[start:index['S_END']]
    pointers=[]
    frames=bytearray()
    for prefix in families:
        tree={}
        for lump,k in enumerate(sprites):
            if k[:4]!=prefix:continue
            for pos in (4,6):
                if len(k)<=pos:break
                frame,rot=ord(k[pos])-65,int(k[pos+1])
                if frame not in tree:tree[frame]=[None]*8
                for direction in ([rot-1] if rot else range(8)):
                    assert tree[frame][direction] is None,(k,direction)
                    tree[frame][direction]=(lump,pos==6)
        pointers.append(len(frames)//28)
        for j in range(len(tree)):
            directs=tree[j]
            assert None not in directs,(prefix,j)
            frames+=pack('<i8h8B',int(len(set(directs))>1),*(a for a,b in directs),*(b for a,b in directs))
    pointers.append(len(frames)//28)
    array('e1_sprite_offsets',pointers)
    define('E1_SPRITES',len(families))
    define('E1_PATCHES',len(sprites))
    add('E1FRAMES',frames)
    # Load-time names for the single status-bar layout, in ST face order.
    faces=[]
    for damage in range(5):
        faces.extend('STFST%d%d'%(damage,j) for j in range(3))
        faces.extend(k%damage for k in ('STFTR%d0','STFTL%d0','STFOUCH%d','STFEVL%d','STFKILL%d'))
    faces+=['STFGOD0','STFDEAD0']
    array('e1_faces',[index[k] for k in faces])
    for k,n,lo in [('STTNUM',10,0),('STYSNUM',10,0),('STGNUM',6,2),('STKEYS',6,0)]:
        ids=[index[k+str(j)] for j in range(lo,lo+n)]
        assert ids==list(range(ids[0],ids[0]+n)),(k,ids)
    # One offset per entry plus sentinel. Contiguous sprite data is preserved.
    out=bytearray(4*(len(kept)+1))
    offsets=[]
    for i,(k,b) in enumerate(kept):
        offsets.append(len(out))
        pack_into('<I',out,i*4,len(out))
        out.extend(b)
    pack_into('<I',out,len(kept)*4,len(out))
    for i,(idx,of) in enumerate(columns):
        addr=offsets[idx if idx>=0 else index['E1COMP']]+of
        assert 0<addr and addr+127<len(out)
        pack_into('<I',out,offsets[index['E1COLS']]+4*i,addr)
    (work/'fast.h').write_text('\n'.join(lines)+'\n')
    report={'textures_in_use':len(used),'textures_in_iwad':len(records),'switch_pairs':len(switch_ids)//2,
        'animations':len(anim),'sprite_frames':len(frames)//28,'header_bytes':4*(len(kept)+1),
        'wall_column_offsets':4*len(columns),'wall_composite_bytes':len(composites),'texture_table_bytes':len(meta),
        'frame_lookup_bytes':len(frames),'resource_bytes':len(out)}
    if levels:
        report['level_image_bytes']=sum(v['bytes'] for v in levels)
        report['level_image_fixups']=sum(v['fixups'] for v in levels)
    (work/'layout.json').write_text(json.dumps(report,indent=2)+'\n')
    return out
