# SPDX-License-Identifier: GPL-2.0-or-later
"""Drop states outside the closed E1 game, and fix the only supported viewport."""
from pathlib import Path
import re,json
def entries(body,keep,limit):
    chosen=[k for k in body if k in keep]
    rest=[k for k in body if k not in keep]
    assert len(chosen)==len(keep)
    return '    '+',\n    '.join(chosen+[limit]+rest)+'\n'
def reduce_info(source,h,things):
    sep='mobjinfo_t mobjinfo[NUMMOBJTYPES] = {'
    parts=source.split(sep)
    raw=re.findall(r'\{\s*// (MT_\w+)\s+(-?\d+),([^}]+)\}',parts[1])
    assert len(raw)==137
    objects=re.findall(r'\{\s*// MT_\w+\s+[^}]+\}',parts[1])
    play_types={'MT_PLAYER','MT_TROOPSHOT','MT_BRUISERSHOT','MT_ROCKET','MT_PUFF','MT_BLOOD','MT_TFOG'}
    play_types.update(k for k,v,text in raw if int(v) in things)
    assert len(play_types)==49
    picked=[z for row,z in zip(raw,objects) if row[0] in play_types]
    types='\n    '+',\n    '.join(picked)+'\n};\n'
    unsupported={'MF_FLOAT','MF_NOCLIP','MF_SKULLFLY','MF_INFLOAT','MF_TELEPORT','MF_SPAWNCEILING'}
    assert not any(k in types for k in unsupported)
    pre,states=parts[0].split('states[NUMSTATES] = {')
    table={m[2]:m[1] for m in re.finditer(r'^\s*(\{SPR_[^,\n]+,.+?\}),?\s*// (S_\w+)',states,re.M)}
    assert len(table)==967
    live={k for i,k in enumerate(table) if i<32 or 49<=i<74 or 90<=i<=101 or 149<=i<174}
    live.update(re.findall(r'\bS_\w+',types))
    # Next-state links are transitive. Blood/puff impact alternatives, weapon
    # flashes and player animation are also selected directly in the C code.
    while True:
        links={name for k in live for name in re.findall(r'\bS_\w+',table[k])}
        if links<=live:break
        live.update(links)
    assert all(k in table for k in live)
    sub='\n'+''.join('    '+table[k]+', // '+k+'\n' for k in table if k in live)+'};\n\n'
    assert all(k in live for k in ('S_BAR1','S_SARG_RUN1','S_SARG_PAIN2','S_PLAY','S_BOSS_DIE7'))
    info=pre+'states[NUMSTATES] = {'+sub+sep+types
    # Unused constants are left outside the live ranges so that the compiler can
    # still parse discarded source routines. No table slot is allocated to them.
    h,n=re.subn(r'    S_NULL,.*?    NUMSTATES\n',entries(table,live,'NUMSTATES'),h,flags=re.S)
    assert n==1
    h,n=re.subn(r'    MT_PLAYER,.*?    NUMMOBJTYPES\n',entries([r[0] for r in raw],play_types,'NUMMOBJTYPES'),h,flags=re.S)
    assert n==1
    return info,h,dict(actors=len(play_types),states=len(live))
def fix(key,s):
    # Exclude unused enemy and weapon bodies before the compiler parses them.
    # In particular the Arch-vile and lost soul have no mobjinfo records.
    cuts={
        'p_enemy':[
            ('// A_KeenDie','// ACTION ROUTINES'),
            ('void A_CPosAttack','void A_TroopAttack'),
            ('void A_HeadAttack','void A_BruisAttack'),
            ('// A_SkelMissile','void A_Scream'),
            ('void A_Hoof','void A_PlayerScream')],
        'p_pspr':[
            ('void\nA_FireBFG','// P_BulletSlope'),
            ('void\nA_FireShotgun2','// A_FireCGun'),
            ('void A_BFGSpray','void P_SetupPsprites')]
    }
    for a,b in cuts.get(key,[]):
        start=s.index(a)
        s=s[:start]+s[s.index(b,start):]
    if key.startswith('r_'):
        fixed_names='viewwidth|scaledviewwidth|viewheight|viewwindowx|viewwindowy|centerx|centery|centerxfrac|centeryfrac|projection|detailshift|pspritescale|pspriteiscale'
        s=re.sub(r'^(fixed_t|int)\s+('+fixed_names+r');[ \t]*$','',s,flags=re.M)
        if key=='r_main':
            s=s[:s.index('    if (setblocks == 11)')]+s[s.index('    colfunc = basecolfunc = R_DrawColumn;'):]
            s=re.sub(r'^\s*pspritei?scale\s*=.*?;','',s,flags=re.M)
        if key=='r_draw':
            start=s.index('    viewwindowx = (SCREENWIDTH-width)')
            end=s.index('\n}',start)
            s=s[:start]+'''    for(i=0;i<SCREENWIDTH;i++)columnofs[i]=i;
    for(i=0;i<168;i++)ylookup[i]=I_VideoBuffer+SCREENWIDTH*i;'''+s[end:]
    if key=='p_pspr':
        start=s.index('    if (player->readyweapon == wp_bfg)')
        end=s.index('    if (ammo == am_noammo',start)
        s=s[:start]+'    count=1;\n'+s[end:]
    if key=='p_enemy':
        # Lastlook 1 means the original scan reaches its stop before player 0.
        # Every other start can find player 0. A second check would see the
        # identical fixed scene. The P_Random draw at spawn stays unchanged.
        start=s.index('    c = 0;',s.index('P_LookForPlayers\n('))
        end=s.index('\n}',start)
        s=s[:start]+'''    int old=actor->lastlook;
    actor->lastlook=0;
    player=players;
    if(old==1 || player->health<=0 || !P_CheckSight(actor,player->mo))return false;
    if(!allaround) {
        an=R_PointToAngle2(actor->x,actor->y,player->mo->x,player->mo->y)-actor->angle;
        if(an>ANG90 && an<ANG270 &&
            P_AproxDistance(player->mo->x-actor->x,player->mo->y-actor->y)>MELEERANGE)return false;
    }
    actor->target=player->mo;
    return true;'''+s[end:]
    return s
