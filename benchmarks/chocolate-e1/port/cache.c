// SPDX-License-Identifier: GPL-2.0-or-later
// Read the fixed tables prepared by prepared.py for this episode.
#ifdef PREPARED
#include "doomdef.h"
#include "r_local.h"
#include "w_wad.h"
#include "platform.h"
#include "indexes.h"
#include "fast.h"

typedef struct {unsigned short column,mask;int height;} Wall;
static const Wall *walls;
static const u32 *columns;
static int heights[E1_TEXTURES],tex[E1_TEXTURES],flats[E1_FLATS];
static fixed_t sw[E1_PATCHES],sx[E1_PATCHES],sy[E1_PATCHES];
static spritedef_t defs[E1_SPRITES];
int firstflat=L_F_START+1,numflats=E1_FLATS,firstspritelump=L_S_START+1;
int *flattranslation=flats,*texturetranslation=tex;
fixed_t *spritewidth=sw,*spriteoffset=sx,*spritetopoffset=sy,*textureheight=heights;
lighttable_t *colormaps;
byte *R_GetColumn(int texture,int x)
{
    const Wall *w=walls+texture;
    return (byte*)resource+columns[w->column+(x&w->mask)];
}
void R_InitData(void)
{
    walls=W_CacheLumpNum(L_E1TEX,0);
    columns=W_CacheLumpNum(L_E1COLS,0);
    colormaps=W_CacheLumpNum(L_COLORMAP,0);
    for(int i=0;i<E1_TEXTURES;i++) {
        heights[i]=walls[i].height;
        tex[i]=i;
    }
    for(int i=0;i<E1_FLATS;i++)flats[i]=i;
    for(int i=0;i<E1_PATCHES;i++){
        patch_t *patch=W_CacheLumpNum(firstspritelump+i,0);
        sw[i]=patch->width*FRACUNIT;
        sx[i]=patch->leftoffset*FRACUNIT;
        sy[i]=patch->topoffset*FRACUNIT;
    }
    sprites=defs;
    numsprites=E1_SPRITES;
    spriteframe_t *frames=W_CacheLumpNum(L_E1FRAMES,0);
    for(int i=0;i<E1_SPRITES;i++) {
        defs[i].spriteframes=frames+e1_sprite_offsets[i];
        defs[i].numframes=e1_sprite_offsets[i+1]-e1_sprite_offsets[i];
    }
}
#endif
