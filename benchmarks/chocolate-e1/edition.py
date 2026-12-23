# SPDX-License-Identifier: GPL-2.0-or-later
"""Source projection for 410d96855b5df5410ff591a90efeafa889119224 only.
All line intervals are one-based and inclusive in the pinned source tree.
"""
from pathlib import Path
import re,shutil
COMMON = 'm_bbox m_fixed tables v_video'.split()
DOOM = '''d_items info m_random p_ceilng p_doors p_enemy p_floor p_inter p_lights
p_map p_maputl p_mobj p_plats p_pspr p_setup p_sight p_spec p_switch p_telept p_tick p_user
r_bsp r_data r_draw r_main r_plane r_segs r_sky r_things st_lib st_stuff am_map'''.split()
# Function addresses in the original 967-entry state table keep code alive even
# if no object in episode one can ever enter those states. Keep the E1 actions.
ACTIONS=set('''Light0 Light1 Light2 WeaponReady Lower Raise Punch ReFire FirePistol FireShotgun
FireCGun GunFlash FireMissile Saw Explode Pain PlayerScream Fall XScream Look Chase FaceTarget
PosAttack Scream SPosAttack BossDeath TroopAttack SargAttack BruisAttack'''.split())

def write(path,body):
    if not path.exists() or body!=path.read_text(encoding='utf-8'):
        path.write_text(body,encoding='utf-8',newline='\n')
def indexed_source(key,s,geometry):
    def between(a,b,body):
        left=s.index(a)
        right=s.index(b,left)
        return s[:left]+body+'\n'+s[right:]
    if key=='p_setup':
        s=between('    // find map name','    leveltime = 0;', '    lumpnum = L_E1M1 + 11*(map-1);')
        s=re.sub(r'R_(?:Flat|Texture)NumForName\((msd?->\w+)\)',r'\1',s)
        s=s.replace('R_InitSprites (sprnames);','R_InitSprites (NULL);')
        if geometry:
            s=between('void P_LoadVertexes (int lump)','void P_LoadThings(int lump)','#include "mapimage.h"')
            s=between('void P_LoadLineDefs (int lump)','// P_SetupLevel','')
            s=between('    // note: most of this ordering is important','    bodyqueslot = 0;', '    open_geometry(lumpnum);')
    if key=='r_things':
        s=between('spriteframe_t\tsprtemp','// GAME FUNCTIONS','')
        s=s.replace('R_InitSpriteDefs (namelist);','')
    if key=='p_switch':
        s=between('switchlist_t alphSwitchList[]','void\nP_StartButton','''
button_t buttonlist[MAXBUTTONS];
#define switchlist e1_switches
#define numswitches ((int)(sizeof(e1_switches)/(sizeof(*e1_switches)*2)))
void P_InitSwitchList(void) {}
''')
    if key=='p_spec':
        s=between('animdef_t\t\tanimdefs[]','// UTILITIES','''
static anim_t anims[]=E1_ANIMATIONS;
#define lastanim (anims+sizeof(anims)/sizeof(*anims))
#define MAXLINEANIMS 64
static short numlinespecials;
static line_t *linespeciallist[MAXLINEANIMS];
void P_InitPicAnims(void) {}
''')
    if key=='st_lib':
        s=between('    if (W_CheckNumForName','\n}', '    sttminus = W_CacheLumpNum(L_STTMINUS,0);')
    if key=='st_stuff':
        s=between('typedef void (*load_callback_t)','void ST_initData(void)','''
void ST_loadData(void)
{
    lu_palette=L_PLAYPAL;
    for(int i=0;i<10;i++) {
        tallnum[i]=W_CacheLumpNum(L_STTNUM0+i,0);
        shortnum[i]=W_CacheLumpNum(L_STYSNUM0+i,0);
    }
    tallpercent=W_CacheLumpNum(L_STTPRCNT,0);
    for(int i=0;i<6;i++){
        keys[i]=W_CacheLumpNum(L_STKEYS0+i,0);
        arms[i][0]=W_CacheLumpNum(L_STGNUM2+i,0);
        arms[i][1]=shortnum[i+2];
    }
    armsbg=W_CacheLumpNum(L_STARMS,0);
    sbar=W_CacheLumpNum(L_STBAR,0);
    for(int i=0;i<ST_NUMFACES;i++)faces[i]=W_CacheLumpNum(e1_faces[i],0);
}
''')
    return s
def project(up,out,features,prepared=False,geometry=False,specialized=False):
    things,specials,sectors=features
    assert specials=={0,1,2,5,7,8,9,11,16,18,20,22,23,26,27,28,31,32,33,34,35,36,46,48,51,62,63,70,76,82,86,88,90,91,97,98,103}
    assert sectors=={0,1,2,3,7,8,9,11,12,13,16}
    src=up/'src'
    if specialized:
        import tight,json
        info,h,stats=tight.reduce_info((src/'doom/info.c').read_text(),(src/'doom/info.h').read_text(),things)
        (out.parent/'actors.json').write_text(json.dumps(stats,indent=2)+'\n')
    out.mkdir(exist_ok=True)
    (out/'doom').mkdir(exist_ok=True)
    write(out/'config.h','#define HAVE_DECL_STRCASECMP 1\n#define HAVE_DECL_STRNCASECMP 1\n')
    for file in [*src.glob('*.h'),*(src/'doom').glob('*.h')]:
        txt=file.read_text(encoding='utf-8')
        if specialized and file.name=='info.h':txt=h
        if file.name in ('deh_misc.h','deh_str.h'):
            txt=txt.replace('#if 0','#if 1')
        if file.name=='deh_str.h':
            txt=txt.replace('#define DEH_snprintf snprintf','#define DEH_snprintf E1_Name\nvoid E1_Name(char *out, size_t cap,const char *fmt,...);')
        if file.name=='i_swap.h':
            txt=txt[:txt.index('#include "SDL_endian.h"')] + '#define SHORT(x) ((signed short)(x))\n#define LONG(x) ((signed int)(x))\n#endif\n'
        if file.name=='p_local.h':
            txt=txt.replace('(MAXINTERCEPTS_ORIGINAL + 61)','2048')
            txt=re.sub(r'(#define MAXSPECIALCROSS\s+)20\b',r'\g<1>128',txt)
        if file.name=='doomstat.h':
            txt=txt.replace('extern  boolean\t\tplayeringame[MAXPLAYERS];','extern const boolean playeringame[MAXPLAYERS];')
        if file.name=='doomdata.h' and prepared:
            txt,n=re.subn(r'char\s+(toptexture|bottomtexture|midtexture|floorpic|ceilingpic)\[8\];',r'short \1;',txt)
            assert n==5
        write(out/file.relative_to(src),txt)
    paths=[]
    for key in COMMON+DOOM:
        if prepared and key=='r_data':continue
        rel=Path('doom' if key in DOOM else '.')/(key+'.c')
        text=(src/rel).read_text(encoding='utf8')
        if specialized and key=='info':text=info
        lines=text.splitlines(keepends=True)
        def cut(a,b,insert=''):
            assert 0<a<=b<=len(lines),(key,a,b,len(lines))
            for line in range(a-1,b):lines[line]=''
            if insert: lines[a-1]=insert+'\n'
        def cases(a,b,keep):
            first=None
            for line in range(a,b+1):
                m=re.match(r'\s*case (\d+):',lines[line-1])
                if m:
                    if first: cut(first,line-1)
                    first=line if int(m[1]) not in keep else None
            if first:cut(first,b)
        if key=='v_video':
            cut(32,32)             # SDL input, only used by the mouse speed overlay
            cut(623,len(lines))    # no screenshots / mouse speed overlay
        if key=='p_setup':
            cut(345,407,'''void P_LoadThings(int lump)
{
    mapthing_t *mt = W_CacheLumpNum(lump, PU_STATIC);
    int n = W_LumpLength(lump) / sizeof(*mt);
    while (n--) P_SpawnMapThing(mt++);
}''')
            cut(680,762,'''static void P_LoadReject(int lump)
{
    rejectmatrix = W_CacheLumpNum(lump, PU_LEVEL);
}''')
        elif key=='p_mobj':
            cut(586,598)           # no deathmatch item respawn queue
        elif key=='p_maputl':
            cut(548,548)
            cut(734,852)
            for i in (605,671): cut(i,i)
            for i in (602,668): lines[i-1]='    if (intercept_p==intercepts+MAXINTERCEPTS) return false;\n'+lines[i-1]
        elif key=='p_map':
            cut(200,200)
            cut(263,266)
            cut(1384,len(lines))
            lines[258]='        if (numspechit >= MAXSPECIALCROSS) return false;\n'+lines[258]
        elif key=='p_inter':
            for a,b in [(404,418),(443,467),(486,503),(569,580),(606,612),(635,641),(650,657),(752,752),(761,764)]:
                cut(a,b)
        elif key=='p_spec':
            cases(563,968,specials)
            cases(1002,1018,specials)
            cut(1434,1439)
            cut(1449,1453)
            cut(1464,1475)
        elif key=='p_switch':
            cases(334,635,specials)
            cut(323,324)
        elif key=='r_main':
            cut(697,711,'''    colfunc = basecolfunc = R_DrawColumn;
    fuzzcolfunc = R_DrawFuzzColumn;
    spanfunc = R_DrawSpan;''')
            cut(782,782)
        elif key=='r_things':
            cut(409,414)
        elif key=='am_map':
            cut(473,473)
            cut(480,517)
            cut(524,524)
            cut(543,543)
            cut(545,545)
            cut(565,565)
            cut(592,760,'''void E1_Zoom(int d) {
    mtof_zoommul = d > 0 ? M_ZOOMIN : d < 0 ? M_ZOOMOUT : FRACUNIT;
}''')
            cut(1370,1370)
        elif key=='st_stuff':
            cut(315,337)
            cut(369,611)
        text=''.join(lines)
        if key=='am_map':
            text=text.replace('if (ftom_zoommul != FRACUNIT)','if (mtof_zoommul != FRACUNIT)')
        if key=='r_data':
            # The column renderer wraps at 128 even on shorter texture composites.
            # Back that final sample with zeroed storage in the Windows heap.
            text=text.replace('Z_Malloc (texturecompositesize[texnum],',
                              'Z_Malloc (texturecompositesize[texnum]+128,')
        if key=='info':
            text=re.sub(r'\{A_(\w+)\}',lambda m:m[0] if m[1] in ACTIONS else '{NULL}',text)
            assert set(re.findall(r'\{A_(\w+)\}',text))==ACTIONS
        if key=='p_mobj':
            text=re.sub(r'// count deathmatch start positions.*?// check for appropriate skill level',
                        '''if (mthing->type == 1) {
        P_SpawnPlayer(mthing);
        return;
    }
    // check for appropriate skill level''',text,flags=re.S)
        if key=='p_user':
            text=text.replace('&& player->powers[pw_strength]))','))')
        if key=='p_pspr':
            mark='if ( (player->cmd.buttons & BT_ATTACK)'
            assert text.count(mark)==1
            text=text.replace(mark,'if ( player->readyweapon!=wp_missile && (player->cmd.buttons & BT_ATTACK)')
        if key=='st_stuff':
            text=re.sub(r'static int\s+lastattackdown = -1;', '', text)
            text=re.sub(r'static int\s+priority = 0;', '', text)
            text=text.replace('void ST_updateFaceWidget(void)','static int lastattackdown = -1, priority;\nvoid ST_updateFaceWidget(void)')
            text=text.replace('    st_faceindex = 0;','    st_faceindex = priority = st_facecount = 0;\n    lastattackdown = -1;')
        if prepared:text=indexed_source(key,text,geometry)
        if specialized:text=tight.fix(key,text)
        # Keep all original includes and then make the closed game mode visible in each TU.
        if key not in ('m_bbox','m_fixed','tables','info','d_items','m_random'):
            includes=list(re.finditer(r'^#include[ \t]+[<"][^>"\n]+[">].*$',text,re.M))
            i=next((m.start() for m in includes if 'png.h' in m[0]),0)
            if i: includes=[m for m in includes if m.end()<i]
            i=max(m.end() for m in includes if m.start()<2800)
            renderer='\n#define E1_RENDERER' if key.startswith('r_') else ''
            text=text[:i]+renderer+'\n#include "scope.h"'+text[i:]
        text='// E1-only variant adapted 23 December 2026. See edition.py for the source changes.\n'+text
        write(out/rel,text)
        paths.append(out/rel)
    return paths
