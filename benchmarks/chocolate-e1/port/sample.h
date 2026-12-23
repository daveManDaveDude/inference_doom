// SPDX-License-Identifier: GPL-2.0-or-later
// Shared observation point for the stock and single-player builds. No pointers.
#ifndef E1_SAMPLE_H
#define E1_SAMPLE_H
extern int prndindex;
enum { E1_FIELDS = 24 };
static void e1_sample(int *v)
{
    player_t *p = &players[0];
    mobj_t *m = p->mo;
    int s[] = {gamemap, gameskill, leveltime, m->x, m->y, m->z, m->angle,
               m->momx, m->momy, m->momz, p->health, p->armorpoints,
               p->readyweapon, p->pendingweapon, p->ammo[0],p->ammo[1],
               p->ammo[3], p->killcount, p->itemcount, p->secretcount,
               prndindex, p->viewz, p->psprites[0].tics,
               m->state - states + (149-S_PLAY)}; // original numbering in the observer
    memcpy(v, s, sizeof(s));
}
#endif
