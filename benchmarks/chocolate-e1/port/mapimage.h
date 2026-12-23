// SPDX-License-Identifier: GPL-2.0-or-later
// Fixed 32-bit data model shared with geometry.py.
#include <stddef.h>
#include "platform.h"
#define SIZE(t,n) _Static_assert(sizeof(t)==n,#t " size")
#define AT(t,f,n) _Static_assert(offsetof(t,f)==n,#t "." #f)
SIZE(void *,4);
SIZE(sector_t,88);AT(sector_t,blockbox,28);AT(sector_t,soundorg.x,56);
AT(sector_t,linecount,80);AT(sector_t,lines,84);
SIZE(side_t,20);AT(side_t,sector,16);
SIZE(line_t,64);AT(line_t,bbox,28);AT(line_t,slopetype,44);
AT(line_t,frontsector,48);AT(line_t,backsector,52);
SIZE(seg_t,32);AT(seg_t,offset,8);AT(seg_t,sidedef,16);AT(seg_t,backsector,28);
SIZE(subsector_t,8);AT(subsector_t,numlines,4);
SIZE(vertex_t,8);SIZE(node_t,52);AT(node_t,children,48);
_Static_assert(BOXTOP==0 && BOXBOTTOM==1 && BOXLEFT==2 && BOXRIGHT==3,"box order");
_Static_assert(ST_HORIZONTAL==0 && ST_VERTICAL==1 && ST_POSITIVE==2 && ST_NEGATIVE==3,"slopes");
_Static_assert(ML_TWOSIDED==4 && MAXRADIUS==32*FRACUNIT && MAPBLOCKSHIFT==23,"map constants");

static void open_geometry(int level)
{
    const u32 *h=W_CacheLumpNum(level+ML_LINEDEFS,0);
    u8 *base=Z_Malloc(h[0],PU_LEVEL,NULL);
    const u8 *source=(const u8*)(h+15);
    memcpy(base,source,h[0]);
    const u8 *steps=source+h[0];
    u32 *ptr=(u32*)base;
    for(u32 i=0;i<h[1];i++) {
        ptr+=steps[i];
        *ptr+=(u32)base;
    }
    numsectors=h[2];numsides=h[3];numlines=h[4];numsegs=h[5];numsubsectors=h[6];
    numvertexes=h[7];numnodes=h[8];
    sectors=(sector_t*)base;
    sides=(side_t*)(base+h[9]);
    lines=(line_t*)(base+h[10]);
    segs=(seg_t*)(base+h[11]);
    subsectors=(subsector_t*)(base+h[12]);
    vertexes=(vertex_t*)(base+h[13]);
    nodes=(node_t*)(base+h[14]);
    blockmaplump=W_CacheLumpNum(level+ML_BLOCKMAP,0);
    blockmap=blockmaplump+4;
    bmaporgx=blockmaplump[0]*FRACUNIT;
    bmaporgy=blockmaplump[1]*FRACUNIT;
    bmapwidth=blockmaplump[2];
    bmapheight=blockmaplump[3];
    blocklinks=Z_Malloc(bmapwidth*bmapheight*sizeof(*blocklinks),PU_LEVEL,NULL);
    rejectmatrix=W_CacheLumpNum(level+ML_REJECT,0);
}
#undef AT
#undef SIZE
