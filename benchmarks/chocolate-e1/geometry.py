# SPDX-License-Identifier: GPL-2.0-or-later
"""Prepare the original p_setup.c level structures for the PE32 data model.
Based on Chocolate Doom 3.1.1 P_Load* and P_GroupLines, adapted 23 Dec 2026.
Every offset below is checked at compile time in port/mapimage.h.
"""
from struct import pack,pack_into,unpack_from,iter_unpack,calcsize

def freeze(kept,marker):
    def read(i,kind):
        return list(iter_unpack('<'+kind,kept[marker+i][1]))
    ld=read(2,'7h')
    sd=read(3,'6h')
    v=read(4,'hh')
    segs=read(5,'hhhhhh')
    sub=read(6,'hh')
    nodes=read(7,'12hHH')
    sect=read(8,'7h')
    orgx,orgy,bw,bh=unpack_from('<4h',kept[marker+10][1])
    links=[[] for _ in sect]
    total=0
    def which(i):return sd[i][-1] if i!=-1 else -1
    for i,row in enumerate(ld):
        front,back=map(which,row[-2:])
        assert front>=0
        links[front].append(i)
        total+=1
        if back!=-1 and front!=back:
            links[back].append(i)
            total+=1
    img=bytearray()
    def allocate(size,count):
        start=len(img)
        img.extend(bytes(count*size))
        return start
    sec=allocate(88,len(sect))
    sides=allocate(20,len(sd))
    lines=allocate(64,len(ld))
    segments=allocate(32,len(segs))
    subs=allocate(8,len(sub))
    buf=allocate(4,total)
    verts=allocate(8,len(v))
    bsp=allocate(52,len(nodes))
    fixes=[]
    def ptr(offset,target):
        assert offset%4==target%4==0
        assert 0<=target<len(img)
        fixes.append(offset//4)
        pack_into('<I',img,offset,target)
    def box(points):
        x,y=zip(*points)
        return max(y),min(y),min(x),max(x)
    for i,(fh,ch,f,c,light,kind,tag) in enumerate(sect):
        p=sec+88*i
        pack_into('<ii5h',img,p,fh<<16,ch<<16,f,c,light,kind,tag)
        span=links[i]
        assert span
        top,bottom,left,right=box(v[j] for k in span for j in ld[k][:2])
        pack_into('<4i',img,p+28,min((top-orgy+32)>>7,bh-1),max(0,(bottom-orgy-32)>>7),
                  max(0,(left-orgx-32)>>7),min((right-orgx+32)>>7,bw-1))
        pack_into('<ii',img,p+56,(right+left)<<15,(top+bottom)<<15)
        pack_into('<i',img,p+80,len(span))
        ptr(p+84,buf)
        for k in span:
            ptr(buf,lines+64*k)
            buf+=4
    assert buf==verts
    for i,(x,y,a,b,c,s) in enumerate(sd):
        p=sides+20*i
        pack_into('<ii3h',img,p,x<<16,y<<16,a,b,c)
        ptr(p+16,sec+88*s)
    for i,(v1,v2,flags,special,tag,front,back) in enumerate(ld):
        p=lines+64*i
        a,b=v[v1],v[v2]
        dx,dy=b[0]-a[0],b[1]-a[1]
        slope=1 if not dx else 0 if not dy else 2 if dx*dy>0 else 3
        ptr(p,verts+8*v1)
        ptr(p+4,verts+8*v2)
        pack_into('<ii5h2x5i',img,p+8,dx<<16,dy<<16,flags,special,tag,front,back,
                  *(n<<16 for n in box((a,b))),slope)
        ptr(p+48,sec+88*which(front))
        if back!=-1:ptr(p+52,sec+88*which(back))
    for i,(v1,v2,ang,ldef,side,offset) in enumerate(segs):
        p=segments+32*i
        ptr(p,verts+8*v1)
        ptr(p+4,verts+8*v2)
        pack_into('<ii',img,p+8,offset<<16,ang<<16)
        row=ld[ldef]
        s=row[5+side]
        assert s>=0
        ptr(p+16,sides+20*s)
        ptr(p+20,lines+64*ldef)
        ptr(p+24,sec+88*which(s))
        if row[2]&4:
            back=row[5+(side^1)]
            assert back!=-1
            ptr(p+28,sec+88*which(back))
    for i,(n,first) in enumerate(sub):
        p=subs+8*i
        ldef,side=segs[first][3:5]
        ptr(p,sec+88*which(ld[ldef][5+side]))
        pack_into('<hh',img,p+4,n,first)
    for i,(x,y) in enumerate(v):
        pack_into('<ii',img,verts+8*i,x<<16,y<<16)
    for i,row in enumerate(nodes):
        pack_into('<12iHH',img,bsp+52*i,*(n<<16 for n in row[:12]),*row[12:])
    # All pointers are aligned and confined to the level image. Consecutive
    # pointer fields are separated by at most one sector record.
    fixes.sort()
    assert len(set(fixes))==len(fixes)
    deltas=bytes(j-i for i,j in zip([0]+fixes,fixes))
    header=pack('<15I',len(img),len(fixes),len(sect),len(sd),len(ld),len(segs),len(sub),len(v),len(nodes),
                sides,lines,segments,subs,verts,bsp)
    for i in range(marker+2,marker+9):
        kept[i]=(kept[i][0],header+img+deltas if i==marker+2 else b'')
    return dict(bytes=len(header)+len(img)+len(deltas),fixups=len(fixes))
