/* C counterpart of v2.2.0 @pickup and @refill. No inline assembly, no
   precomputed result table, no switch on a WAD type. Compile as a separate TU.
   The three sounds are queued by the original @sound in every variant. */
#include "layout.h"
extern void SOUNDABI SOUNDNAME(u32 sample);

static void refill(Thing *t,unsigned row,unsigned quantity,unsigned slot)
{
    if ((quantity==10 || row==20) && (t->flags & 0x80))
        quantity >>= 1;
    if (PLAYER->skill==0 || PLAYER->skill==8)
        quantity *= 2;
    int value=PLAYER->ammo[slot]+(int)quantity;
    if (value>PLAYER->limit[slot])
        value=PLAYER->limit[slot];
    PLAYER->ammo[slot]=value;
}

#ifdef ESI_INPUT
/* GNU C lets us name the input register. These builds use the game's
   calling convention directly. GCC generates every machine instruction.
   The compiler flags make EAX, ECX and EDX callee-saved as well. */
register Thing *incoming __asm__("esi");
void ENTRY(void)
{
    Thing *t=incoming;
#else
void FAST ENTRY(Thing *t)
{
#endif
    float dx=t->x-PLAYER->x, dy=t->y-PLAYER->y;
    if (dx*dx+dy*dy>REACH2) return;
    float dz=t->z-PLAYER->z;
    /* UCOMISS followed by JB also rejects an unordered lower comparison. */
    if (dz>ZHIGH || !(dz>=ZLOW)) return;

    unsigned i;
    for (i=0;i<25;i++)
        if (LOOKUP[i].type==t->kind) break;
    if (i==25) return;

    int amount=LOOKUP[i].amount;
    unsigned n=LOOKUP[i].target;
    unsigned sound=0;
    if (i<5) {
        int cap=200;
        if (i==4) {
            sound=1;
        } else if (i>=2) {
            cap=100;
            if (PLAYER->points[0]>=cap) return;
        } else if (n && PLAYER->points[1]<=0) {
            PLAYER->armor_type=n;
        }
        int value=PLAYER->points[n]+amount;
        PLAYER->points[n]=(value>cap)?cap:value;
    } else if (i<7) {
        if (PLAYER->points[1]>=amount) return;
        PLAYER->points[1]=amount;
        PLAYER->armor_type=n;
    } else if (i<10) {
        PLAYER->keys|=amount;
    } else if (i<14) {
        sound=1;
        int time=amount*2100;
        /* Each target byte is relative to the engine's 0x500180 base. */
        *(int *)(HERE(0x500180u)+n)=time?time:1;
    } else if (i==24) {
        unsigned was=PLAYER->pack;
        PLAYER->pack=was|1;
        if (!(was&1))
            for (unsigned j=0;j<4;j++) PLAYER->limit[j]*=2;
        for (unsigned j=0;j<4;j++) refill(t,i,BACKPACK[j],j);
    } else {
        if (i>=20) {
            unsigned weapon=i-17, mask=1u<<weapon;
            unsigned before=PLAYER->weapons;
            sound=2;
            PLAYER->weapons=before|mask;
            if (!(before&mask)) {
                PLAYER->pending=weapon;
                PLAYER->weapon_tics=55;
                if (!amount) goto take;
                goto add;
            }
        }
        if (!amount || PLAYER->ammo[n]>=PLAYER->limit[n]) return;
    add:
        refill(t,i,amount,n);
    }
take:
    PLAYER->message=MESSAGE_BASE+64*i;
    PLAYER->message_tics=88;
    SOUNDNAME(SAMPLE_POINTERS[sound]);
    if (t->flags&16) PLAYER->items++;
    t->state=0;
    t->flags=0;
    PLAYER->flash=8;
}
