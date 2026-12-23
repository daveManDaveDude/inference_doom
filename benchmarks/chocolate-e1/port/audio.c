// SPDX-License-Identifier: GPL-2.0-or-later
// Eight mono voices at 11025 Hz. Resources are converted by pack.py.
#include "doomdef.h"
#include "doomstat.h"
#include "s_sound.h"
#include "sounds.h"
#include "m_random.h"
#include "w_wad.h"
#include "platform.h"
#include "indexes.h"

int sound_count,midi_count,track;
s16 pcm[SAMPLES];
typedef struct {const u8 *src;int remaining,gain;void *origin;} Voice;
static Voice slots[8];
static int cursor;
static const u8 *begin,*event;
static int due;
void cancel_sounds(void) {memset(slots,0,sizeof(slots));cursor=0;}
void S_StopSound(mobj_t *m)
{
    for(int i=0;i<8;i++) if(m==slots[i].origin) slots[i].remaining=0;
}
void S_StartSound(void *origin,int id)
{
    if(id==sfx_chgun)id=sfx_pistol;
    if((u32)id>=sizeof(sfx_index)/sizeof(*sfx_index))return;
    int n=sfx_index[id],gain=64;
    mobj_t *o=origin,*p=players[0].mo;
    if(o&&p&&o!=p) {
        int x=o->x-p->x,y=o->y-p->y;
        if(x<0)x=-x;
        if(y<0)y=-y;
        int distance=x+y-((x<y?x:y)>>1);
        int left=(1200*FRACUNIT-distance)>>16;
        if(left<0)left=0;
        if(left<1000)gain=gamemap==8?15+49*left/1000:64*left/1000;
        if(!gain)return;
    }
    // Chocolate advances the menu/HUD random stream for pitch even with pitch off.
    if(id!=sfx_itemup && id!=sfx_tink)M_Random();
    if(!n)return;
    int i;
    for(i=0;i<8;i++) if(slots[i].remaining && slots[i].origin==origin)break;
    if(i==8)for(i=0;i<8 && slots[i].remaining;i++);
    if(i==8)i=cursor++&7;
    slots[i]=(Voice){W_CacheLumpNum(n,0),W_LumpLength(n),gain,origin};
    sound_count++;
}
void mix(void)
{
    for(int j=0;j<SAMPLES;j++) {
        int out=0;
        for(Voice *v=slots;v<slots+8;v++) if(v->remaining) {
            out+=(*v->src++-128)*v->gain;
            v->remaining--;
        }
        if(out>32767)out=32767;
        if(out< -32768)out=-32768;
        pcm[j]=silent?0:out;
    }
}
static int delay(void) {return event[0]+256*event[1];}
void change_song(int which)
{
    midi_out(0);
    track=which;
    begin=event=W_CacheLumpNum(music_index[which],0);
    due=delay();
}
void S_Start(void)
{
    cancel_sounds();
    change_song(gamemap);
}
void music_step(void)
{
    if(no_music)return;
    while(due<4) {
        if(!event[2]) {midi_out(0);event=begin;}
        else {
            midi_out(event[2]|(event[3]<<8)|(event[4]<<16));
            midi_count++;
            event+=5;
        }
        due+=delay();
    }
    due-=4;
}
