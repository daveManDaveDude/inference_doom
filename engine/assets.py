# SPDX-License-Identifier: GPL-2.0-or-later
"""Decode the supplied DOOM1.WAD and read constant tables from the reference source."""
import hashlib
import json
from pathlib import Path
import re
import struct

from .layout import *
from .storage import blob, reserve, put, table, word

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'reference/chocolate-doom/src/doom'
CACHE = Path(__file__).with_name('tables.json')
WAD = Path('third_party/doom_shareware/doom1.wad')
WAD_SHA256 = '1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771'


class WadError(ValueError):
    """Missing or unsupported game data supplied by the player."""


def read_wad():
    for path in (ROOT / WAD, ROOT / 'build' / WAD):
        if path.is_file():
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != WAD_SHA256:
                raise WadError(f'{path} does not match the DOOM shareware v1.9 WAD. See README.md.')
            return raw
    raise WadError(f'Game data is distributed separately. Place your DOOM shareware v1.9 '
                   f'file at {WAD.as_posix()} and run the build again. See README.md.')


def source_tables():
    # Only data initializers. No parsing of function bodies or generated object code.
    info = (SOURCE / 'info.c').read_text()
    random = (SOURCE / 'm_random.c').read_text()
    strings = (SOURCE / 'd_englsh.h').read_text()
    numbers = re.search(r'rndtable\[256\]\s*=\s*\{([^}]+)', random)[1]
    rnd = list(map(int, re.findall(r'\d+', numbers)))
    assert len(rnd) == 256
    messages = dict(re.findall(r'#define\s+((?:GOT|PD_|HUSTR_E1M)\w+)\s+"([^"]+)"', strings))
    states = {}
    pattern = r'{SPR_(\w+),(\d+),(-?\d+),{(\w+)},(\w+),\d+,\d+},?\s*//\s*(\w+)'
    for sprite, num, duration, action, nxt, name in re.findall(pattern, info):
        states[name] = [sprite, int(num), int(duration), action, nxt]
    things = {}
    for body in re.findall(r'\{\s*// MT_\w+\s+(.*?)\}', info, re.S):
        obj = {key:val.strip(' ,\t').replace('*FRACUNIT', '')
               for val, key in re.findall(r'(.+?)//\s*(\w+)', body)}
        if int(obj['doomednum']) > 0:
            things[obj['doomednum']] = obj
    finale = re.search(r'#define E1TEXT(.*?)#define E2TEXT', strings, re.S)[1]
    story = ''.join(re.findall(r'"([^"]*)"',finale)).replace('\\n','\n')
    notice = {
        'source': 'Chocolate Doom src/doom/info.c, m_random.c and d_englsh.h',
        'copyright': ['Copyright(C) 1993-1996 Id Software, Inc.',
                      'Copyright(C) 2005-2014 Simon Howard'],
        'changes': '2026-12-22: Inference DOOM extracted selected data and text into JSON.',
        'license': 'GPL-2.0-or-later',
        'terms': [
            'This program is free software; you can redistribute it and/or '
            'modify it under the terms of the GNU General Public License '
            'as published by the Free Software Foundation; either version 2 '
            'of the License, or (at your option) any later version.',
            'This program is distributed in the hope that it will be useful, '
            'but WITHOUT ANY WARRANTY; without even the implied warranty of '
            'MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the '
            'GNU General Public License for more details.'
        ],
        'details': 'See ../COPYING.md and ../NOTICE.md.'
    }
    return dict(_notice=notice, random=rnd, messages=messages, states=states, things=things, story=story)


def name8(s):
    return s.split(b'\0')[0].decode('ascii').upper()


def unpack(raw, fmt, offset=0):
    return struct.unpack_from('<'+fmt, raw, offset)


def mus(raw):
    # MUS groups end with a variable-length delay measured in 1/140 s.
    assert raw[:4] == b'MUS\x1a'
    pos = unpack(raw, 'H', 6)[0]
    def get():
        nonlocal pos
        pos += 1
        return raw[pos-1]
    velocity = [100]*16
    ticks = 0
    events = []
    ctrls = [0,0,1,7,10,11,91,93,64,67,120,123,126,127,121]
    while True:
        tag = get()
        op, ch = (tag >> 4) & 7, tag & 15
        ch = 9 if ch == 15 else ch + (ch >= 9)
        if op == 6:
            break
        x = get()
        if op == 0:
            msg = 0x80 | (x << 8)
        elif op == 1:
            if x & 128:
                velocity[ch] = get()
            msg = 0x90 | ((x & 127) << 8) | (velocity[ch] << 16)
        elif op == 2:
            msg = 0xe0 | ((x & 1) << 14) | ((x >> 1) << 16)
        elif op == 3:
            msg = 0xb0 | (ctrls[x] << 8)
        elif op == 4:
            y = get() & 127
            if x == 3:
                y = y*2//5
            msg = 0xc0 | (y << 8) if x == 0 else 0xb0 | (ctrls[x] << 8) | (y << 16)
        else:
            raise ValueError('Bad MUS event')
        events += [ticks, msg | ch]
        if tag & 128:
            delay = 0
            while True:
                x = get()
                delay = delay*128 + (x & 127)
                if x < 128:
                    break
            ticks += delay
    return table(*events, max(ticks, 1), 0)


class Assets:
    def __init__(self):
        raw = read_wad()
        count_, offset = unpack(raw, 'II', 4)
        self.lumps = [(name8(k),raw[p:p+n]) for p,n,k in
                      struct.iter_unpack('<II8s', raw[offset:offset+count_*16])]
        self.wad = dict(self.lumps)
        self.data = source_tables() if (SOURCE/'info.c').is_file() else json.loads(CACHE.read_text())
        self.rnd = blob(bytes(self.data['random']))
        self.msg = self.data['messages']
        self.patches, self.pictures, self.textures, self.flats = {}, {}, {}, {}
        self.sfx = {}
        for k, data in self.lumps:
            if k.startswith('DS'):
                fmt, rate, n = unpack(data, 'HHI')
                assert fmt == 3 and rate in (11025, 22050) and n >= 32
                samples = data[24:8+n-16:rate//11025]
                self.sfx[k[2:].lower()] = blob(word(len(samples)) + samples)
        self.music = table(*(mus(self.wad['D_'+s]) for s in
                             ['INTRO']+[f'E1M{i}' for i in range(1,10)]+['INTER','VICTOR']))
        self.cmap = blob(self.wad['COLORMAP'])
        self.palette = blob(b''.join(bytes([b,g,r,0]) for r,g,b in struct.iter_unpack('BBB',self.wad['PLAYPAL'])))
        self.read_textures()
        self.sky = self.texture('SKY1')
        self.read_frames()
        self.infos = {}

    def records(self, level_number, k, fmt):
        j = self.lumps.index((f'E1M{level_number}', b''))
        return list(struct.iter_unpack('<'+fmt, self.lumps[j+k][1]))

    def patch(self, name):
        if name in self.patches:
            return self.patches[name]
        data = self.wad[name]
        w,h,left,top = unpack(data, 'hhhh')
        columns = []
        for pos in unpack(data, f'{w}I', 8):
            col = [256]*h
            while data[pos] != 255:
                y, length = data[pos:pos+2]
                col[y:y+length] = data[pos+3:pos+3+length]
                pos += 4+length
            assert len(col) == h
            columns.append(col)
        result = w,h,left,top,columns
        self.patches[name] = result
        return result

    def pic(self, name, flip=False):
        key = name,flip
        if key not in self.pictures:
            w,h,left,top,columns = self.patch(name)
            if flip:
                columns = columns[::-1]
                left = w-left
            vals = [v for col in columns for v in col]
            self.pictures[key] = blob(struct.pack(f'<4i{len(vals)}H',w,h,left,top,*vals))
        return self.pictures[key]

    def read_textures(self):
        names = self.wad['PNAMES']
        patches = [name8(s) for s, in struct.iter_unpack('8s', names[4:])]
        tex = self.wad['TEXTURE1']
        self.definition = {}
        for offset in unpack(tex, '%dI'%unpack(tex,'I')[0], 4):
            k,w,h,n = unpack(tex, '8s4xhh4xh', offset)
            layers = []
            for i in range(n):
                x,y,p = unpack(tex, 'hhh', offset+22+i*10)
                layers.append((x,y,patches[p]))
            self.definition[name8(k)] = (w,h,layers)

    def texture(self, k):
        if k == '-':
            return 0
        if k in self.textures:
            return self.textures[k]
        w,h,layers = self.definition[k]
        # Doom wraps wall columns at 128 and uses the largest power of two
        # not exceeding the stated width for horizontal wrapping.
        width = 1 << (w.bit_length()-1)
        cols = [[256]*128 for _ in range(width)]
        for x,y,p in layers:
            pw,ph,_,_,patch = self.patch(p)
            for i in range(max(-x,0),min(pw,width-x)):
                for j in range(max(-y,0),min(ph,128-y)):
                    color = patch[i][j]
                    if color != 256:
                        cols[x+i][y+j] = color
        vals = [v for col in cols for v in col]
        ptr = blob(struct.pack(f'<2i{len(vals)}H',width-1,h,*vals))
        self.textures[k] = ptr
        return ptr

    def flat(self, k):
        if k == 'F_SKY1':
            return 0
        if k not in self.flats:
            anim = ['NUKAGE1','NUKAGE2','NUKAGE3']
            if k in anim:
                ptr = blob(b''.join(self.wad[n] for n in anim*2))
                for i,n in enumerate(anim):
                    self.flats[n] = ptr+4096*i
            else:
                assert len(self.wad[k]) == 4096, k
                self.flats[k] = blob(self.wad[k])
        return self.flats[k]

    def read_frames(self):
        states = self.data['states']
        lookup = {}
        for k,_ in self.lumps:
            if not re.fullmatch(r'[A-Z0-9]{4}[A-Z][0-8]([A-Z][0-8])?',k):
                continue
            for i in range(4,len(k),2):
                lookup[k[:4]+k[i:i+2]] = (k, i == 6)
        self.frame = {'S_NULL':0, '0':0}
        pics = {}
        for state,(sprite,num,*_) in states.items():
            if state == 'S_NULL':
                continue
            key = sprite+chr(65+(num & 255))
            if key not in pics:
                if key+'0' in lookup:
                    names = [lookup[key+'0']]*8
                elif all(key+str(i) in lookup for i in range(1,9)):
                    names = [lookup[key+str(i)] for i in range(1,9)]
                else:
                    continue
                pics[key] = table(*(self.pic(*q) for q in names))
            self.frame[state] = reserve(Frame.size)
        for state,addr in self.frame.items():
            if not addr:
                continue
            sprite,num,duration,action,nxt = states[state]
            # G_InitNew accelerates just this contiguous set of demon states.
            fast = self.frame['S_SARG_RUN1'] <= addr <= self.frame['S_SARG_PAIN2']
            put(addr,pics[sprite+chr(65+(num&255))],duration,
                ACTIONS.index(action) if action in ACTIONS else 0,
                self.frame.get(nxt,0),num>>15,duration//2 if fast else duration)

    def info(self, kind):
        if kind in self.infos:
            return self.infos[kind]
        fields = self.data['things'][str(kind)]
        flags = sum(flag for name,flag in [
            ('MF_SOLID',SOLID), ('MF_SHOOTABLE',SHOOT), ('MF_COUNTKILL',MONSTER),
            ('MF_SPECIAL',PICKUP), ('MF_COUNTITEM',ITEM), ('MF_SHADOW',SHADOW)]
            if name in fields['flags'])
        states = [self.frame[fields[x+'state']] for x in
                  ['spawn','see','pain','melee','missile','death','xdeath']]
        sounds = [self.sfx.get(fields[k+'sound'].removeprefix('sfx_'),0) for k in ['see','pain','death']]
        addr = table(*states,float(fields['speed']),int(fields['painchance']),*sounds)
        self.infos[kind] = addr, flags, int(fields['spawnhealth']), float(fields['radius']), states[0]
        return self.infos[kind]
