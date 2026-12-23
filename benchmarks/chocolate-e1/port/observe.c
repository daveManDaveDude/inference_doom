// SPDX-License-Identifier: GPL-2.0-or-later
// Optional read-only world-state records for replay and streaming.
#include "doomdef.h"
#include "doomstat.h"
#include "p_local.h"
#include "r_local.h"
#include "platform.h"
int diagnostic_state(int *d)
{
    player_t *p=players;
    int *q=d;
    *q++=p->mo->subsector->sector-sectors;
    *q++=p->psprites[0].state?p->psprites[0].state-states:0;
    *q++=p->mo->floorz;
    *q++=p->mo->ceilingz;
    *q++=totalkills;
    *q++=numsectors;
    for(int i=0;i<numsectors;i++) {
        *q++=sectors[i].floorheight;
        *q++=sectors[i].ceilingheight;
        *q++=sectors[i].special;
        *q++=!!sectors[i].specialdata;
    }
    for(thinker_t *t=thinkercap.next;t!=&thinkercap;t=t->next){
        if(t->function.acp1!=(actionf_p1)P_MobjThinker)continue;
        mobj_t *m=(mobj_t*)t;
        if(m==p->mo)continue;
        if(q-d>=32750)fatal_line(__LINE__);
        *q++=m->x;
        *q++=m->y;
        *q++=m->z;
        *q++=m->type;
        *q++=m->health;
        *q++=m->radius>>16;
        *q++=m->flags;
        *q++=m->state-states;
        *q++=m->subsector->sector-sectors;
        *q++=m->spawnpoint.type;
    }
    return q-d;
}
