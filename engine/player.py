# SPDX-License-Identifier: GPL-2.0-or-later
"""Player inventory, pickup rules, damage and psprite sequences."""
from .trace import *


def emit(assets):
    sfx = assets.sfx
    fn('damage_player')  # eax = raw damage
    pushad()
    cmp(hp,0); j('le','done')
    cmp(god,0); j('ne','done')
    cmp(skill,0); j('ne','armor'); shr(a,1)
    mark('armor')
    cmp(armor,0); j('le','health')
    mov(b,a); mov(c,3); cmp(armorclass,2); j('ne','third'); dec(c)
    mark('third')
    xor(d,d); div(c); cmp(a,armor); cmov('g',a,armor)
    sub(armor,a); sub(b,a); mov(a,b)
    mark('health')
    sub(hp,a)
    # The E1M8 exit room ends the episode at low health. Hits from the
    # ambush here must leave the player alive until the next sector tick.
    mov(c,sector); cmp(m(c,S.special),11); j('ne','palette')
    cmp(hp,0); j('g','palette'); mov(hp,1)
    mark('palette')
    add(hurt,a); cmp(hurt,50); j('le','face'); mov(hurt,50)
    mark('face')
    cmp(hp,0); j('le','dead')
    sound(sfx['plpain']); jmp('done')
    mark('dead')
    mov(hp,0); mov(waittime,25); mov(hurt,48); sound(sfx['pldeth'])
    mark('done')
    popad(); ret()

    fn('pickup')  # esi -> object
    fm(0,m(si,T.x)); fsub(0,px); fm(1,m(si,T.y)); fsub(1,py)
    fmul(0,0); fmul(1,1); fadd(0,1); fcmp(0,36.**2); j('a','done')
    fm(0,m(si,T.z)); fsub(0,feet); fcmp(0,56.); j('a','done'); fcmp(0,-8.); j('b','done')
    simple = {
        2014:(hp,1,200,'HTHBONUS'),2015:(armor,1,200,'ARMBONUS'),
        2011:(hp,10,100,'STIM'),2012:(hp,25,100,'MEDIKIT'),2013:(hp,100,200,'SUPER')}
    gear = {2018:(1,'ARMOR'),2019:(2,'MEGA')}
    cards = {5:(1,'BLUECARD'),6:(2,'YELWCARD'),13:(4,'REDCARD')}
    powers = {2024:(invisible,2100,'INVIS'),2025:(suit,2100,'SUIT'),
              2026:(reveal,1,'MAP'),2045:(visor,4200,'VISOR')}
    boxes = {2007:(0,10,'CLIP'),2048:(0,50,'CLIPBOX'),2008:(1,4,'SHELLS'),
             2049:(1,20,'SHELLBOX'),2010:(2,1,'ROCKET'),2046:(2,5,'ROCKBOX')}
    guns = {2001:(3,1,8,'SHOTGUN'),2002:(4,0,20,'CHAINGUN'),
            2003:(5,2,2,'LAUNCHER'),2005:(6,0,0,'CHAINSAW')}
    mov(b,m(si,T.kind))
    for kind in [*simple,*gear,*cards,*powers,*boxes,*guns,8]:
        cmp(b,kind); j('e',str(kind))
    ret()

    def get_ammo(idx,count):
        add_to = ammo+idx*4
        mov(c,count)
        if count in (10,8):
            full = unique()
            test(m(si,T.flags),DROP); j('z',full); shr(c,1); mark(full)
        normal,double = unique(),unique()
        cmp(skill,0); j('e',double); cmp(skill,NIGHTMARE); j('ne',normal)
        mark(double)
        shl(c,1); mark(normal)
        mov(a,add_to); add(a,c); cmp(a,maximum+idx*4); cmov('g',a,maximum+idx*4)
        mov(add_to,a)

    def take(key,fx='itemup'):
        notify(assets.msg['GOT'+key])
        sound(sfx[fx]); jmp('take')

    for kind,(field,amount,cap,key) in simple.items():
        mark(str(kind))
        if cap == 100:
            cmp(field,cap); j('ge','done')
        if kind == 2015:
            cmp(armor,0); j('g','helmet'); mov(armorclass,1); mark('helmet')
        add(field,amount); cmp(field,cap); j('le',key); mov(field,cap); mark(key)
        take(key,'getpow' if kind == 2013 else 'itemup')
    for kind,(rank,key) in gear.items():
        mark(str(kind)); cmp(armor,rank*100); j('ge','done')
        mov(armor,rank*100); mov(armorclass,rank); take(key)
    for kind,(bit,key) in cards.items():
        mark(str(kind)); bor(keys,bit); take(key)
    for kind,(field,time,key) in powers.items():
        mark(str(kind)); mov(field,time); take(key,'getpow')
    for kind,(idx,count_,key) in boxes.items():
        mark(str(kind)); mov(a,ammo+4*idx); cmp(a,maximum+4*idx); j('ge','done')
        get_ammo(idx,count_); take(key)
    for kind,(gun,idx,count_,key) in guns.items():
        mark(str(kind)); test(weapons,1<<gun); j('z',key)
        if count_:
            mov(a,ammo+4*idx); cmp(a,maximum+4*idx); j('ge','done'); jmp(key+'ammo')
        else:
            jmp('done')
        mark(key)
        bor(weapons,1<<gun); mov(newweapon,gun); mov(face_time,55)
        mark(key+'ammo')
        if count_:
            get_ammo(idx,count_)
        take(key,'wpnup')
    mark('8')
    cmp(backpack,0); j('ne','pack')
    mov(backpack,1)
    for i in range(4):
        shl(maximum+4*i,1)
    mark('pack')
    for i,count_ in enumerate((10,4,1,20)):
        get_ammo(i,count_)
    take('BACKPACK')
    mark('take')
    test(m(si,T.flags),ITEM); j('z','remove'); inc(items)
    mark('remove')
    mov(m(si,T.state),0); mov(m(si,T.flags),0); mov(bonus,8)
    mark('done')
    ret()

    # Derive held weapon, muzzle-flash and recovery frames from info.c.
    def sequence(name):
        frames = []
        while name in assets.data['states'] and name != 'S_NULL':
            _,_,duration,action,nxt = assets.data['states'][name]
            if action in ('A_WeaponReady','A_ReFire','A_Light0'):
                break
            frames += [assets.frame[name]]*duration
            name = nxt
        return frames

    names = ['','PUNCH','PISTOL','SGUN','CHAIN','MISSILE','SAW']
    ammo_for = [-1,-1,0,1,0,2,-1]
    assets.ammo_for = table(
        *(ammo.p+i*4 if i>=0 else 0 for i in ammo_for))
    assets.ready = table(0,*(assets.frame['S_'+name] for name in names[1:]))
    attacks = []
    for i,name in enumerate(names[1:],1):
        gun = sequence('S_'+name+'1')
        flashname = ['','','PISTOLFLASH','SGUNFLASH1','CHAINFLASH1','MISSILEFLASH1',''][i]
        light = sequence('S_'+flashname) if flashname else []
        if i in (4,6):
            gun = gun[:4]
        delay = [0,4,4,3,0,8,0][i]
        frames = []
        for t,pic in enumerate(gun):
            index = t-(delay if i in (2,3) else 0)
            frames += [pic,light[index] if 0<=index<len(light) else 0]
        attacks.append(table(len(gun),delay,*frames))
    attack_table = table(0,*attacks)
    fn('weapon')
    mov(flashframe,0); mov(flash,0)
    for i in range(1,6):
        skip = unique()
        test(pressed,W1<<(i-1)); j('z',skip)
        if i == 1:
            test(weapons,64); j('z','fist'); cmp(weapon,6); j('e','fist')
            mov(newweapon,6); jmp(skip); mark('fist')
        test(weapons,1<<i); j('z',skip); mov(newweapon,i); mark(skip)
    cmp(cooldown,0); j('g','sequence')
    mov(b,weapon)
    cmp(newweapon,0); j('e','raise')
    cmp(b,newweapon); j('e','same')
    add(gunoffset,8); cmp(gunoffset,96); j('l','idle')
    mov(b,newweapon); mov(weapon,b); cmp(b,6); j('ne','same'); sound(sfx['sawup'])
    mark('same')
    mov(newweapon,0)
    mark('raise')
    cmp(gunoffset,0); j('le','ready'); sub(gunoffset,8); jmp('idle')
    mark('ready')
    test(buttons,FIRE); j('z','stop')
    cmp(b,5); j('ne','ammo'); test(pressed,FIRE); j('z','stop')
    mark('ammo')
    mov(c,at(assets.ammo_for,b)); test(c,c); j('z','start')
    cmp(m(c),0); j('le','empty')
    mark('start')
    mov(c,at(attack_table,b)); mov(a,m(c)); mov(cooldown,a); mov(firetime,0)
    mark('sequence')
    mov(b,weapon); mov(di,at(attack_table,b)); mov(c,firetime)
    mov(a,at(di,c,8,8)); mov(gunframe,a)
    mov(a,at(di,c,8,12)); mov(flashframe,a); test(a,a); j('z','trigger')
    mov(flash,1)
    mark('trigger')
    cmp(c,m(di,4)); j('ne','next')
    mov(d,at(assets.ammo_for,b)); test(d,d); j('z','fire')
    dec(m(d))
    mark('fire')
    mov(noise,15); inc(shotcount); call('fire')
    mark('next')
    inc(firetime); dec(cooldown); ret()
    mark('empty')
    for i in (4,3,2,6,1):
        skip = unique()
        test(weapons,1<<i); j('z',skip)
        if ammo_for[i]>=0:
            cmp(ammo+ammo_for[i]*4,0); j('le',skip)
        mov(newweapon,i); jmp('stop'); mark(skip)
    mark('stop')
    mov(shotcount,0)
    mark('idle')
    mov(a,at(assets.ready,b)); mov(gunframe,a)
    cmp(b,6); j('ne','done')
    test(tic,4); j('z','done'); mov(gunframe,assets.frame['S_SAWB'])
    mark('done')
    ret()
