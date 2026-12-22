# SPDX-License-Identifier: GPL-2.0-or-later
"""Expand IWAD map records into native read-only tables and reset images."""
import math
from .assets import name8
from .layout import *
from .storage import reserve, put, string, table


def sec(n):
    return sectors + n*S.size


def side(n):
    return sides + n*Side.size if n != 65535 else 0


def line(n):
    return lines + n*L.size


manual = {1,26,27,28,31,32,33,34}
crossing = {2,5,8,16,22,35,36,76,82,86,88,90,91,97,98}
switches = {7,9,11,18,20,23,51,62,63,70,103}


class Map:
    def __init__(self, assets, number):
        self.assets, self.number = assets, number
        def get(k, fmt):
            return assets.records(number, k, fmt)
        self.things = get(1,'5h')
        self.lines = get(2,'7H')
        self.sides = get(3,'hh8s8s8sH')
        self.verts = get(4,'hh')
        self.segs = get(5,'6H')
        self.subs = get(6,'HH')
        self.nodes = get(7,'12hHH')
        self.secs = get(8,'hh8s8shhh')
        assert len(self.lines) <= MAXLINES and len(self.secs) <= MAXSECS
        assert len(self.sides) <= MAXLINES*2 and len(self.things) < MAXTHINGS
        self.adj = [[] for _ in self.secs]
        self.out = [[] for _ in self.secs]
        for *_,f,r in self.lines:
            if r != 65535:
                i,j = self.sides[f][-1],self.sides[r][-1]
                if i != j:
                    self.adj[i].append(j)
                    self.adj[j].append(i)
                    self.out[i].append(j)

    def leaf(self, index):
        seg = self.segs[self.subs[index & 32767][1]]
        side_id = self.lines[seg[3]][5+seg[4]]
        return self.sides[side_id][-1]

    def point(self,x,y):
        n = len(self.nodes)-1
        while n < 32768:
            nx,ny,dx,dy,*_,right,left = self.nodes[n]
            n = right if (y-ny)*dx < (x-nx)*dy else left
        return self.leaf(n)

    def nodes_table(self):
        ptr = reserve(len(self.nodes)*Node.size)
        def child(n):
            return sec(self.leaf(n)) if n & 32768 else ptr+n*Node.size
        for i,(x,y,dx,dy,*_,right,left) in enumerate(self.nodes):
            put(ptr+i*Node.size,float(x),float(y),float(dx),float(dy),child(right),child(left))
        return ptr+(len(self.nodes)-1)*Node.size

    def targets(self, special, tag, front=0, back=65535):
        # Resolve topology only. Movement, activation and countdowns happen in x86.
        if special in (0,11,48,51):
            return 0
        if special == 97:
            for x,y,ang,k,_ in self.things:
                dest = self.point(x,y)
                if k == 14 and self.secs[dest][-1] == tag:
                    return table(sec(dest),TELEPORT,float(x),float(y),ang*8192//360,0)
            raise ValueError('Missing teleport destination')
        if special in manual:
            targets = [self.sides[back][-1]]
        else:
            targets = [i for i,s in enumerate(self.secs) if s[-1] == tag and tag]
        commands = []
        for i in targets:
            floor,ceil,texture,*_ = self.secs[i]
            around = [self.secs[j] for j in self.adj[i]] or [self.secs[i]]
            lowest = min(s[0] for s in around)
            high = min(s[1] for s in around)
            replace = 0
            if special in (1,2,26,27,28,31,32,33,34,46,63,86,90,103):
                motion = DOOR if special in (1,26,27,28,63,90) else OPEN
                height,speed = high-4,2
            elif special in (16,76):
                motion,height,speed = CLOSE,floor,2
            elif special in (62,88):
                motion,height,speed = LIFT,min(floor,lowest),4
            elif special in (23,82):
                motion,height,speed = FLOOR,min(floor,lowest),1
            elif special in (36,70,98):
                motion,height,speed = FLOOR,max(s[0] for s in around),4
                if height != floor:
                    height += 8
            elif special in (5,91):
                motion,height,speed = FLOOR,min(high,ceil),1
            elif special in (18,20,22):
                motion,height,speed = FLOOR,min((s[0] for s in around if s[0]>floor),default=floor),1
                if special in (20,22):
                    replace = sec(self.sides[front][-1])
            elif special == 35:
                motion,height,speed = DARK,35,0
            elif special in (7,8):
                seen = set()
                while i not in seen:
                    floor += 8
                    seen.add(i)
                    commands += [sec(i),STAIRS,floor,1,0]
                    i = next((q for q in self.out[i] if q not in seen and self.secs[q][2]==texture),i)
                continue
            elif special == 9:
                ring = self.adj[i][0]
                outer = next(q for q in self.adj[ring] if q != i)
                height = self.secs[outer][0]
                commands += [sec(ring),FLOOR,height,1,sec(outer)]
                motion,speed = FLOOR,1
            else:
                raise ValueError(f'Unhandled line type {special}')
            commands += [sec(i),motion,height,speed,replace]
        return table(*commands,0) if commands else 0

    def encode(self):
        assets = self.assets
        reset = []
        def chunk(dst, values):
            initial = table(*values)
            reset.extend([dst, initial, len(values)])
            return initial
        secdata = []
        for i,(floor,ceil,flat,roof,light,special,tag) in enumerate(self.secs):
            dark = min([light]+[self.secs[j][4] for j in self.adj[i]])
            if dark == light and special in (2,3,12,13):
                dark = 0
            secdata.extend([floor,ceil,assets.flat(name8(flat)),assets.flat(name8(roof)),
                            light,special,tag,light,dark,0,0,0,0,0,i*17,0])
        chunk(sectors,secdata)
        sidedata = []
        for x,y,top,bot,mid,n in self.sides:
            names = list(map(name8,(top,bot,mid)))
            field,alt = 0,0
            for off,k in zip([Side.top,Side.bottom,Side.mid],names):
                if k.startswith(('SW1','SW2')):
                    field = off
                    alt = assets.texture(('SW2' if k[2]=='1' else 'SW1')+k[3:])
                    break
            sidedata += [sec(n),x,y,*map(assets.texture,names),field,alt]
        chunk(sides,sidedata)
        linedata,specials = [],[]
        for i,(u,v,flags,special,tag,f,r) in enumerate(self.lines):
            x,y = self.verts[u]
            x2,y2 = self.verts[v]
            dx,dy = x2-x,y2-y
            length = math.hypot(dx,dy)
            trigger = (USE if special in manual|switches else CROSS if special in crossing
                       else GUN if special==46 else 0)
            key = {26:1,27:2,28:4,32:1,33:4,34:2}.get(special,0)
            actions = self.targets(special,tag,f,r)
            if special:
                specials.append(line(i))
            linedata += [float(x),float(y),float(x2),float(y2),float(dx),float(dy),
                         length,1/max(1,length**2),side(f),side(r),flags,special,tag,trigger,key,actions,0,0]
        chunk(lines,linedata)
        objects = []
        for x,y,ang,k,mask in self.things:
            n = self.point(x,y)
            z = self.secs[n][0]
            if k == 1:
                start = [float(x),float(y),ang*8192//360,sec(n),float(z+41),float(z)]
            if k in (1,2,3,4,11,14) or mask & 16:
                continue
            info,flags,hp_,radius,st = assets.info(k)
            if mask & 8:
                flags |= AMBUSH
            duration = assets.data['states'][assets.data['things'][str(k)]['spawnstate']][2]
            tics = 1+len(objects)%duration if duration>0 else -1
            objects += [float(x),float(y),float(z),ang*8192//360,sec(n),info,st,tics,hp_,flags,
                        k,radius,mask,0,8,0,0,0,0,0,0]
        spawns = chunk(things,objects)
        chunk(px,start)
        chunk(line_end,[line(len(self.lines)),sec(len(self.secs)),things+len(objects)*4,
                        self.nodes_table(),table(*specials,0),self.targets(23,666),spawns])
        chunk(total_s,[sum(s[5]==9 for s in self.secs)])
        chunk(message,[string(assets.msg['HUSTR_E1M%d'%self.number].upper()),105])
        return table(*reset,0)


def pack(assets):
    assets.levels = table(0,*(Map(assets,i).encode() for i in range(1,10)))
