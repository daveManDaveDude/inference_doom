# SPDX-License-Identifier: GPL-2.0-or-later
"""First-person animation sequences from the Chocolate Doom state graph."""
from .layout import ammo
from .storage import table


def sequences(assets):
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
        *(ammo+i*4 if i>=0 else 0 for i in ammo_for))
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
    return assets.ammo_for, assets.ready, attack_table
