// SPDX-License-Identifier: GPL-2.0-or-later
// Episode-one front end for Chocolate Doom 3.1.1. Adapted 23 Dec 2026
// from src/doom/g_game.c, d_main.c and st_stuff.c (id Software, Simon Howard).
#include "doomdef.h"
#include "doomstat.h"
#include "d_event.h"
#include "p_local.h"
#include "p_setup.h"
#include "p_tick.h"
#include "r_local.h"
#include "r_sky.h"
#include "m_random.h"
#include "s_sound.h"
#include "st_stuff.h"
#include "am_map.h"
#include "v_video.h"
#include "i_video.h"
#include "g_game.h"
#include "platform.h"
#include "sample.h"
#ifdef PREPARED
#include "fast.h"
#endif
extern int fuzzpos;
extern int maxammo[NUMAMMO];
extern void AM_Start(void), AM_LevelInit(void), E1_Zoom(int d);

const boolean playeringame[MAXPLAYERS]={1};
player_t players[MAXPLAYERS];
int gamemap, gametic, totalitems, totalkills, totalsecret, bodyqueslot;
int menuactive, paused, quit_now, mouse_on, silent, no_music, scene, selected, map_choice, skill_choice;
int destination, stage_tics, visited, alert;
int screenblocks=10, detailLevel;
gamestate_t gamestate;
skill_t gameskill;
boolean respawnmonsters;
wbstartstruct_t wminfo;
static player_t *const p=players;
static int exit_to;
const char *message;
u32 pressed;
static u32 previous;
static int death_tics;

enum { NORMAL_WEAPONS=0x9f, MAX_HISTORY=131072, SEEN_BYTES=176 };
typedef struct {
    int level,skill,seen,health,armor,armor_class,backpack,weapon,owned;
    int ammo[NUMAMMO],god,rnd;
} Entry;
typedef struct {
    u32 signature,check;
    Entry entry;
    int count,fuzz;
    u8 mapped[SEEN_BYTES];
    Input commands[];
} History;
static History *history,*backup;
#define logbook (*history)
#define slot (*backup)
static int slot_bytes,capacity;
#define BASE ((int)__builtin_offsetof(History,commands))
#define BYTES(count) (BASE+(int)sizeof(Input)*(count))
static void reserve(void)
{
    // On disk keep the same 131072-tick limit as Inference. Beyond that point,
    // retain the whole current level and the last snapshot in this process.
    int next=capacity+MAX_HISTORY;
    History *a=zone_alloc(BYTES(next),0),*b=zone_alloc(BYTES(next),0);
    if(history) {
        memcpy(a,history,BYTES(logbook.count));
        memcpy(b,backup,slot_bytes);
        zone_free(history);
        zone_free(backup);
    }
    history=a;backup=b;capacity=next;
}

static int owned(void)
{
    int mask=0;
    for (int i=0;i<NUMWEAPONS;i++) if(p->weaponowned[i]) mask|=1<<i;
    return mask;
}
static void give(int mask)
{
    for(int i=0;i<NUMWEAPONS;i++) p->weaponowned[i]=(mask>>i)&1;
}
void notice(const char *s) { message=s; alert=55; }
void G_PlayerReborn(int player) { fatal_line(__LINE__); } // handled before P_SetupLevel
void G_ExitLevel(void) { exit_to=gamemap==9?4:gamemap+1; }
void G_SecretExitLevel(void) { exit_to=9; }

static void load_entry(void)
{
    Entry *e=&logbook.entry;
    int fast=e->skill==sk_nightmare;
    if (fast != respawnmonsters) {
        for(int i=S_SARG_RUN1;i<=S_SARG_PAIN2;i++)
            states[i].tics=fast?(states[i].tics>>1):(states[i].tics<<1);
        mobjinfo[MT_BRUISERSHOT].speed=(fast?20:15)*FRACUNIT;
        mobjinfo[MT_TROOPSHOT].speed=(fast?20:10)*FRACUNIT;
    }
    respawnmonsters=fast;
    gameskill=e->skill; gamemap=e->level;
    visited=e->seen;
    exit_to=scene=paused=menuactive=alert=destination=stage_tics=death_tics=0;
    gamestate=GS_LEVEL;
    automapactive=0;
    fuzzpos=0;
    gametic=0;
    M_ClearRandom();
    prndindex=e->rnd;
    memset(p,0,sizeof(*p));
    p->playerstate=PST_LIVE;
    p->health=e->health;
    p->armorpoints=e->armor;
    p->armortype=e->armor_class;
    p->backpack=e->backpack;
    p->readyweapon=p->pendingweapon=e->weapon;
    p->cheats=e->god;
    p->attackdown=p->usedown=1;
    give(e->owned);
    for(int i=0;i<NUMAMMO;i++) {
        p->ammo[i]=e->ammo[i];
        p->maxammo[i]=maxammo[i]*(1+p->backpack);
    }
    P_SetupLevel(1,gamemap,1,gameskill);
    AM_LevelInit();
    logbook.count=0;
}
static void start(int map,int skill)
{
    logbook.entry=(Entry){.level=map,.skill=skill,.health=100,.weapon=wp_pistol,
                          .owned=3,.ammo={50,0,0,0}};
    load_entry();
}
void init_game(int level,int skill)
{
    if((unsigned)(level-1)>=9 || (unsigned)skill>=5) fatal_line(__LINE__);
    reserve();
    init_resources();
    V_RestoreBuffer();
    R_Init();
    P_Init();
    ST_Init();
#ifdef PREPARED
    skyflatnum=E1_SKYFLAT;
    skytexture=E1_SKY;
#else
    skyflatnum=R_FlatNumForName(SKYFLATNAME);
    skytexture=R_TextureNumForName("SKY1");
#endif
    R_ExecuteSetViewSize();
    start(level,skill);
}
static void advance(void)
{
    Entry *e=&logbook.entry;
    e->level=destination; e->skill=gameskill; e->seen=visited;
    e->health=p->health; e->armor=p->armorpoints; e->armor_class=p->armortype;
    e->weapon=p->readyweapon; e->backpack=p->backpack; e->owned=owned();
    e->god=p->cheats&CF_GODMODE; e->rnd=prndindex;
    memcpy(e->ammo,p->ammo,sizeof(e->ammo));
    load_entry();
}
static void simulate(Input c)
{
    u32 b=c.buttons;
    if(gameskill!=sk_nightmare) {
        if(b&GOD) {
            p->cheats^=CF_GODMODE;
            if(p->cheats&CF_GODMODE) p->mo->health=p->health=100;
            notice((p->cheats&CF_GODMODE)?"GOD MODE ON":"GOD MODE OFF");
        }
        if(b&ARSENAL) {
            give(NORMAL_WEAPONS);
            p->armorpoints=200; p->armortype=2;
            for(int i=0;i<3;i++)p->cards[i]=1;
            memcpy(p->ammo,p->maxammo,sizeof(p->ammo));
            notice("VERY HAPPY AMMO ADDED");
        }
    }
    if(b&MAP) {if(automapactive) AM_Stop(); else AM_Start();}
    E1_Zoom(!!(b&PLUS)-!!(b&MINUS));
    p->cmd.forwardmove=c.forward; p->cmd.sidemove=c.side; p->cmd.angleturn=c.turn;
    p->cmd.buttons=(b&FIRE?BT_ATTACK:0)|(b&USE?BT_USE:0);
    if(p->readyweapon==wp_missile && !(b&FIRE))p->attackdown=0;
    int choice=(b>>12)&31;
    if(choice) p->cmd.buttons|=BT_CHANGE|(__builtin_ctz((u32)choice)<<BT_WEAPONSHIFT);
    if(alert) alert--;
    P_Ticker();
    ST_Ticker();
    AM_Ticker();
    gametic++;
    // Preserve the 320 cosmetic draws consumed by the opening screen melt.
    if(gametic==2)for(int i=0;i<WIDTH;i++)M_Random();
    if(p->message) {notice(p->message);p->message=NULL;}
    if(p->health<=0) death_tics++;
    if(exit_to) {
        destination=exit_to;
        visited|=1<<(gamemap-1);
        scene=gamemap==8?STORY:RESULTS;
        stage_tics=0;
        alert=0;
        change_song(scene==STORY?11:10);
    }
}
static u32 checksum(History *h,int bytes)
{
    const u8 *q=(const u8*)h;
    u32 value=0;
    for(int i=8;i<bytes;i++)value=value*33+q[i];
    return value;
}
static int valid(History *s,int bytes)
{
    Entry *e=&s->entry;
    if(bytes<BASE || s->signature!=0x31533145u || (u32)s->count>(u32)capacity ||
       bytes!=BASE+(int)sizeof(Input)*s->count || s->check!=checksum(s,bytes) ||
       (u32)s->fuzz>=50 || (u32)(e->level-1)>=9 || (u32)e->skill>=5 ||
       (u32)(e->health-1)>=200 || (u32)e->armor>200 || (u32)e->armor_class>2 ||
       (u32)e->backpack>1 || (u32)e->rnd>255 || (e->owned&~NORMAL_WEAPONS) ||
       (e->owned&3)!=3 || (u32)e->weapon>=NUMWEAPONS || !(e->owned&(1<<e->weapon)) ||
       (e->god&~CF_GODMODE) || (e->seen&~511))return 0;
    for(int i=0;i<NUMAMMO;i++)if((u32)e->ammo[i]>(u32)(maxammo[i]*(1+e->backpack)))return 0;
    for(int i=0;i<s->count;i++){
        Input *c=&s->commands[i];
        if(c->forward>50||c->forward< -50||c->side>50||c->side< -50)return 0;
    }
    return 1;
}
static void quick_save(void)
{
    logbook.signature=0x31533145u;
    logbook.fuzz=fuzzpos;
    memset(logbook.mapped,0,sizeof(logbook.mapped));
    for(int i=0;i<numlines;i++)if(lines[i].flags&ML_MAPPED)
        logbook.mapped[i>>3]|=1<<(i&7);
    slot_bytes=BASE+logbook.count*sizeof(Input);
    logbook.check=checksum(&logbook,slot_bytes);
    memcpy(&slot,&logbook,slot_bytes);
    notice(logbook.count<=MAX_HISTORY&&save_data(&slot,slot_bytes,1)?"GAME SAVED":"SAVED IN MEMORY");
}
static void quick_load(void)
{
    if(!slot_bytes) slot_bytes=save_data(&slot,BYTES(MAX_HISTORY),0);
    if(!valid(&slot,slot_bytes)) {slot_bytes=0;notice("NO VALID SAVE");return;}
    memcpy(&logbook,&slot,slot_bytes);
    load_entry();
    for(int i=0;i<slot.count;i++) {
        simulate(slot.commands[i]);
        if(scene||p->health<=0) {start(slot.entry.level,slot.entry.skill);notice("BAD SAVE");return;}
        if(i+1<slot.count)mix();  // The host mixes the loaded tick once.
    }
    logbook.count=slot.count;
    fuzzpos=slot.fuzz;
    for(int i=0;i<numlines;i++) if(slot.mapped[i>>3]&(1<<(i&7)))lines[i].flags|=ML_MAPPED;
    notice("GAME LOADED");
}


static void mute_music(void)
{
    no_music^=1;
    change_song(track);
    notice(no_music?"MUSIC OFF":"MUSIC ON");
}
static void mute_sfx(void)
{
    silent^=1;
    notice(silent?"SOUND OFF":"SOUND ON");
}
static void menu(u32 e)
{
    int enter=(e&(ENTER|USE))!=0;
    if(menuactive==2) {if(enter) menuactive=1;return;}
    int d=!!(e&(RIGHT|STRAFE_R))-!!(e&(LEFT|STRAFE_L));
    if(e&UP) selected=(selected+6)%7;
    if(e&DOWN) selected=(selected+1)%7;
    switch(selected) {
    case 0: if(enter) menuactive=0;break;
    case 1: map_choice=1+(map_choice+8+d)%9;
            if(enter) start(map_choice,skill_choice);
            break;
    case 2: skill_choice=(skill_choice+5+(enter?1:d))%5;break;
    case 3: if(d||enter)mute_sfx();break;
    case 4: if(d||enter)mute_music();break;
    case 5: if(enter)menuactive=2;break;
    case 6: if(enter)quit_now=1;break;
    }
}
void tick(Input in)
{
    u32 b=in.buttons;
    u32 e=pressed=b&~previous;
    previous=b;
    if(e&FULL)toggle_fullscreen();
    if(e&MOUSE){mouse_on^=1;notice(mouse_on?"MOUSE ON":"MOUSE OFF");}
    if(e&MUTE)mute_sfx();
    if(e&MUSIC)mute_music();
    if(e&ESC) {
        if(menuactive) menuactive--;
        else {menuactive=1;selected=0;map_choice=gamemap;skill_choice=gameskill;}
        return;
    }
    if(menuactive) {menu(e);return;}
    if(e&LOAD){quick_load();return;}
    if(e&RESTART){start(gamemap,gameskill);return;}
    if(e&PAUSE) {paused^=1;return;}
    if(paused)return;
    if(scene) {
        stage_tics++;
        int next=(e&(FIRE|USE|ENTER))&&stage_tics>8;
        if(scene==RESULTS && (next||stage_tics>=350)) {scene=DEST;stage_tics=0;}
        else if(scene==DEST && (next||stage_tics>=140)) advance();
        else if(scene==STORY) {
            if((next&&stage_tics>=1400)||stage_tics>=1750) {scene=CREDITS;stage_tics=0;}
            else if(next)stage_tics=1400;
        } else if(scene==CREDITS && (next||stage_tics>=525)) start(1,gameskill);
        return;
    }
    if(p->health<=0 && ((death_tics>24&&(e&(FIRE|USE|ENTER)))||p->playerstate==PST_REBORN)) {
        start(gamemap,gameskill);return;
    }
    if((e&SAVE)&&p->health>0)quick_save();
    in.buttons=(b&(FIRE|USE|ONE|TWO|THREE|FOUR|FIVE|PLUS|MINUS))|(e&(MAP|GOD|ARSENAL));
    if(logbook.count==capacity)reserve();
    logbook.commands[logbook.count++]=in;
    simulate(in);
}
void get_status(int *v)
{
    e1_sample(v);
    int cards=0;
    for(int i=0;i<NUMCARDS;i++)cards|=p->cards[i]<<i;
    int more[]={scene,stage_tics,destination,visited,menuactive,selected,map_choice,skill_choice,
        paused,automapactive,silent,no_music,mouse_on,p->cheats,owned(),cards,
        sound_count,midi_count,track,alert,logbook.count,death_tics,exit_to,p->weaponowned[wp_chainsaw]};
    memcpy(v+E1_FIELDS,more,sizeof(more));
}
