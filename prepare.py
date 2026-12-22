# SPDX-License-Identifier: GPL-2.0-or-later
"""Convert a local shareware WAD into non-executable data, independently of build.py."""
import math
import struct

from engine import assets, maps, resources, weapons
from engine.storage import START, Address, data, put, rebasing_records

# The first 128 KiB contain fixed tables referenced by the literal instructions.
used = bytearray(0x20000)


def block(at, raw):
    if at < 0 or at+len(raw) > len(used) or any(used[at:at+len(raw)]):
        raise ValueError(f'Overlapping data at {at:x}')
    used[at:at+len(raw)] = b'\x01' * len(raw)
    data[at:at+len(raw)] = raw


def values(at, *items):
    block(at, bytes(4*len(items)))
    put(START+at, *items)


def strings(at, labels, width=64):
    for i,label in enumerate(labels):
        if len(label) >= width:
            raise ValueError(label)
        block(at+width*i, label.encode('ascii')+b'\0')


def graphics(a):
    # Fixed lookup tables for faces, weapons, fonts and intermissions.
    def pics(at, names):
        values(at, *(a.pic(name) for name in names))
    values(0x400, *(a.pic(f'STCFN{i:03d}') if f'STCFN{i:03d}' in a.wad else 0 for i in range(128)))
    for at, prefix in [(0x600,'STTNUM'),(0x640,'STYSNUM'),(0x680,'WINUM')]:
        pics(at, [prefix+str(i) for i in range(10)])
    pics(0x700, ['STF'+key for i in range(5) for key in
                 [f'ST{i}0',f'ST{i}1',f'ST{i}2',f'OUCH{i}',f'EVL{i}',f'KILL{i}']])
    pics(0x780, ['STFGOD0','STFDEAD0','STBAR','STARMS','STTPRCNT'])
    pics(0x7a0, ['STGNUM'+str(i) for i in range(2,8)])
    pics(0x7c0, ['STKEYS'+str(i) for i in range(3)])
    pics(0x800, ['M_PAUSE','M_DOOM','M_SKULL1','M_SKULL2','WIMAP0','WIF','WIOSTK',
                 'WIOSTI','WISCRT2','WIPCNT','WITIME','WIPAR','WICOLON','WISPLAT',
                 'WIURH0','WIENTER','CREDIT'])
    pics(0x850, [f'WIA0{i:02d}{k:02d}' for i in range(10) for k in range(3)])
    pics(0x8d0, [f'WILV0{i}' for i in range(9)])
    values(0x900, 0,30,75,120,90,165,180,180,30,165)
    values(0x940, *[Address(START+0x3000+64*i) for i in range(10)])
    values(0x980, a.flat('FLOOR4_8'))
    values(0x990, *(a.texture('SLADRIP'+str(i)) for i in range(1,4)))
    values(0x9a0, a.flats['NUKAGE1'],a.flats['NUKAGE3'],a.sky+8,a.cmap,a.palette)
    values(0x10000, *(math.sin(i*math.tau/8192) for i in range(10240)))
    values(0x1a000, *(round(-math.atan((x-159.5)/160)*8192/math.tau) for x in range(320)))
    values(0x1a500, *((x-159.5)/160 for x in range(320)))
    values(0x1aa00, *(160/(83.5-y) for y in range(168)))
    block(0x1ad00, bytes(min(24,2048//(i+1)) for i in range(8192)))


def gameplay(a):
    values(0, *map(float, [
        0,1,2,3, 4,6,7,10, 15,16,20,22, 24,28,32,40,
        41,56,60,62, 64,72,80,84, 128,160,256,484, 1296,1800,2048,2304,
        -1,-6,-8,-24, -160,-1e20,0.00001,0.001534, 0.0039,0.00625,0.02,0.16,
        0.25,0.5,0.90625,24.25, 83.5,25/32,-25/32,24/32, -24/32,40/24,-9,12,
        -12,21,-21,8, -4,9,-3,5]))
    values(0x100, *(1./(1<<i) for i in range(6)))
    if a.rnd != START + len(used):
        raise ValueError('Expected the random number table at 0xa20000')
    values(0x120, a.rnd, a.levels, a.music, *weapons.sequences(a))
    values(0x140, *(a.frame['S_'+k] for k in (
        'CLIP SHOT BLOOD1 PUFF1 ROCKET TBALL1 BRBALL1 TBALLX1 BRBALLX1 EXPLODE1 TFOG SAWB').split()))
    values(0x200, *(a.sfx[k] for k in (
        'plpain pldeth itemup getpow wpnup pstop oof swtchx swtchn pstart doropn dorcls '
        'telept itmbk claw shotgn pistol punch rlaunc sawful firsht firxpl rxplod sawup').split()))
    keys = ('HTHBONUS ARMBONUS STIM MEDIKIT SUPER ARMOR MEGA BLUECARD YELWCARD REDCARD '
            'INVIS SUIT MAP VISOR CLIP CLIPBOX SHELLS SHELLBOX ROCKET ROCKBOX SHOTGUN '
            'CHAINGUN LAUNCHER CHAINSAW BACKPACK').split()
    strings(0x2000, [a.msg['GOT'+k].upper() for k in keys])
    strings(0x2800, [a.msg['PD_'+k+'K'].upper() for k in ('BLUE','YELLOW','RED')])
    strings(0x2900, ['A SECRET IS REVEALED!', 'DEGREELESSNESS MODE ON', 'DEGREELESSNESS MODE OFF',
                     'VERY HAPPY AMMO ADDED','SOUND ON','SOUND OFF','MUSIC ON','MUSIC OFF',
                     'MOUSE TURNING ON','MOUSE TURNING OFF','GAME SAVED','SAVED FOR THIS SESSION ONLY',
                     'GAME LOADED','INVALID SAVE FILE','NO QUICKSAVE YET'])
    strings(0x3040, [a.msg[f'HUSTR_E1M{i}'].upper() for i in range(1,10)])
    strings(0x3400, [a.data['story'].upper()], 1024)
    strings(0x3800, ['PRESS USE TO RESTART','PRESS USE TO CONTINUE','PRESS USE TO ENTER',
                     'ARROWS TO CHOOSE   ENTER TO SELECT','F6 SAVE   F9 LOAD   F11 FULLSCREEN',
                     'ESC TO RETURN TO MENU','ON','OFF'])
    strings(0x4000, ['RESUME','START','SKILL','SOUND','MUSIC','CONTROLS','QUIT'])
    strings(0x4200, ["I'M TOO YOUNG TO DIE",'HEY, NOT TOO ROUGH','HURT ME PLENTY',
                     'ULTRA-VIOLENCE','NIGHTMARE!'])
    strings(0x4400, ['FORWARD / BACK','W / S OR UP / DOWN','STRAFE','A / D','TURN','LEFT / RIGHT',
                     'MOUSE TURN','F1 TO TOGGLE','RUN','HOLD SHIFT','FIRE','CTRL OR LEFT CLICK',
                     'USE','E, SPACE OR RIGHT CLICK','WEAPONS','1 TO 5','AUTOMAP','TAB, - / + TO ZOOM',
                     'SAVE / LOAD','F6 / F9','SOUND / MUSIC','F7 / F8','PAUSE / RESTART','P / R',
                     'FULLSCREEN','F11'])


def host():
    block(0x1000, struct.pack('<HHIIHHH',1,1,11025,22050,2,16,0))
    block(0x1020, struct.pack('<IiiHH6I',40,320,-200,1,32,0,320*200*4,0,0,0,0))
    keys = [(87,38),(83,40),(37,),(39,),(65,),(68,),(16,),(17,1),(32,69,2),(9,),(27,),
            (13,),(49,),(50,),(51,),(52,),(53,),(117,),(120,),(118,),(112,),(82,),
            (122,),(119,),(187,),(189,),(80,)]
    lookup = {k:1<<bit for bit,group in enumerate(keys) for k in group}
    values(0x1100, *(lookup.get(i,0) for i in range(256)))
    strings(0x1500, [' -replay',' -stream',' -windowtest','controls.bin','capture.bin','window.bin',
                     'inference-doom.sav','inference-doom.sav.tmp','InferenceDoomWindow',' -selftest'])
    strings(0x1800, ['DOOM  |  Knee-Deep in the Dead    -    ESC menu    F1 mouse    F11 fullscreen'],128)


def padded(raw):
    return raw + bytes(-len(raw) % 512)


def main():
    a = assets.Assets()
    maps.pack(a)
    gameplay(a)
    graphics(a)
    host()
    icons = b''.join(resources.icon_pixels(a, size) for size in (16, 32, 48, 64))
    reloc = b''.join(rebasing_records())
    # The PE header is literal. Reject a changed layout before replacing any file.
    if (len(data), len(icons), len(reloc)) != (0x825238, 0x7ce0, 0x19d18):
        raise assets.WadError('The prepared data lengths differ from the v2.0.0 layout.')
    dest = assets.ROOT / 'build' / 'data'
    dest.mkdir(exist_ok=True, parents=True)
    for name, part in [('assets', padded(data)), ('icons', icons), ('pointers', padded(reloc))]:
        (dest / (name + '.bin')).write_bytes(part)
        print(f'{name}.bin {len(part):,} bytes')


if __name__ == '__main__':
    try:
        main()
    except assets.WadError as error:
        raise SystemExit(str(error)) from None
