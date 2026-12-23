// SPDX-License-Identifier: GPL-2.0-or-later
// Fixed E1 HUD, menu and results. Adapted 23 Dec 2026 from Chocolate Doom's
// d_main.c, hu_stuff.c, wi_stuff.c and f_finale.c (id Software, Simon Howard).
#include "doomdef.h"
#include "doomstat.h"
#include "d_event.h"
#include "d_englsh.h"
#include "p_local.h"
#include "r_local.h"
#include "st_stuff.h"
#include "am_map.h"
#include "w_wad.h"
#include "v_video.h"
#include "i_video.h"
#include "platform.h"
#include "indexes.h"
u8 pixels[AREA];
pixel_t *I_VideoBuffer=pixels;
u32 colors[256];
static const char *const title[]={HUSTR_E1M1,HUSTR_E1M2,HUSTR_E1M3,HUSTR_E1M4,HUSTR_E1M5,
    HUSTR_E1M6,HUSTR_E1M7,HUSTR_E1M8,HUSTR_E1M9};
void I_SetPalette(byte *pal)
{
    for(int i=0;i<256;i++,pal+=3)colors[i]=(pal[0]<<16)|(pal[1]<<8)|pal[2];
}
static u8 clean_bar[32*WIDTH];
void rgb_frame(u32 *dest)
{
    for(int i=0;i<AREA;i++) dest[i]=colors[pixels[i]];
    if(menuactive && !scene)memcpy(pixels+168*WIDTH,clean_bar,sizeof(clean_bar));
}
static void *lump(int i){return W_CacheLumpNum(i,0);}
static int pic(int x,int y,int n)
{
    patch_t *b=lump(n);
    int w=b->width;
    if(x<0)x=(WIDTH-w)/2;
    int left=x-b->leftoffset,top=y-b->topoffset;
    if(left>=0 && top>=0 && left+w<=WIDTH && top+b->height<=HEIGHT)V_DrawPatch(x,y,b);
    return w;
}
static void text(int x,int y,const char *s,int limit)
{
    int x0=x;
    while(*s && limit-->0) {
        int c=*s++;
        if(c=='\n') {x=x0;y+=11;continue;}
        if(c>='a' && c<='z')c-=32;
        x+=(c>=33&&c<=95)?pic(x,y,font_index[c-33]):4;
    }
}
#define line(x,y,s) text(x,y,s,2048)
static void show_menu(void)
{
    static const char *const labels[]={"RESUME","START","SKILL","EFFECTS","MUSIC","CONTROLS","QUIT"};
    static const char *const skills[]={"I'M TOO YOUNG TO DIE","HEY, NOT TOO ROUGH","HURT ME PLENTY",
                                      "ULTRA-VIOLENCE","NIGHTMARE!"};
    const u8 *shade=(const u8*)lump(L_COLORMAP)+24*256;
    for(int i=0;i<AREA;i++)pixels[i]=shade[pixels[i]];
    if(menuactive==2) {
        line(30,12,"CONTROLS\n\nW S OR UP DOWN     MOVE\nA D     STRAFE\nLEFT RIGHT     TURN\n"
            "SHIFT     RUN\nCTRL OR LEFT CLICK     FIRE\nE SPACE OR RIGHT CLICK     USE\n"
            "1-5     SELECT WEAPON\nTAB     MAP      - +     ZOOM\nF1     MOUSE       F11     FULLSCREEN\n"
            "F6 F9     SAVE LOAD\nF7 F8     EFFECTS MUSIC\nP     PAUSE        R     RESTART\n\nESC     BACK");
        return;
    }
    pic(-1,4,L_M_DOOM);
    for(int i=0;i<7;i++)line(48,71+16*i,labels[i]);
    pic(22,65+16*selected,L_M_SKULL1+((gametic>>3)&1));
    line(124,87,title[map_choice-1]);
    line(124,103,skills[skill_choice]);
    line(124,119,silent?"OFF":"ON");
    line(124,135,no_music?"OFF":"ON");
    line(47,188,"ARROWS TO CHANGE     ENTER TO SELECT");
}
static void number(int right,int y,int n,int digits)
{
    do {
        pic(right-=11,y,L_WINUM0+n%10);
        n/=10;
    } while(--digits>0 || n);
}
static void clock_value(int x,int y,int seconds)
{
    number(x,y,seconds%60,2);
    pic(x-27,y,L_WICOLON);
    number(x-27,y,seconds/60,1);
}
static void intermission(void)
{
    static const u8 anim[][3]={{224,104,0},{184,160,13},{112,136,26},{72,112,6},{88,96,19},
        {64,48,32},{192,40,12},{136,16,25},{80,16,5},{64,24,18}};
    static const u8 place[][2]={{185,164},{148,143},{69,122},{209,102},{116,89},
                                {166,55},{71,56},{135,29},{71,24}};
    static const u8 par[]={30,75,120,90,165,180,180,30,165};
    static const unsigned short label[]={L_WIOSTK,L_WIOSTI,L_WISCRT2};
    pic(0,0,L_WIMAP0);
    for(int i=0;i<10;i++)
        pic(anim[i][0],anim[i][1],anim_index[i]+((stage_tics+anim[i][2])/11)%3);
    if(scene==DEST){
        pic(-1,2,L_WIENTER);
        pic(-1,17,L_WILV00+destination-1);
        for(int i=0;i<9;i++) {
            if(visited&(1<<i))pic(place[i][0],place[i][1],L_WISPLAT);
            if(i==destination-1 && (stage_tics&31)<21)pic(place[i][0],place[i][1],L_WIURH0);
        }
        return;
    }
    pic(-1,2,L_WILV00+gamemap-1);
    pic(-1,17,L_WIF);
    int total[]={totalkills,totalitems,totalsecret};
    int found[]={players[0].killcount,players[0].itemcount,players[0].secretcount};
    for(int i=0;i<3;i++) {
        int y=50+i*18,score=found[i]*100/(total[i]?total[i]:1);
        int count=stage_tics*2;
        pic(50,y,label[i]);
        number(257,y,score<count?score:count,1);
        pic(257,y,L_WIPCNT);
    }
    pic(16,168,L_WITIME);clock_value(145,168,leveltime/TICRATE);
    pic(176,168,L_WIPAR);clock_value(304,168,par[gamemap-1]);
}
void draw(void)
{
    if(!scene) {
        if(automapactive)AM_Drawer();
        ST_Drawer(false,false);
        if(!automapactive)R_RenderPlayerView(players);
        return;
    }
    I_SetPalette(lump(L_PLAYPAL));
    if(scene==CREDITS)pic(0,0,L_CREDIT);
    else if(scene==STORY) {
        u8 *tile=lump(L_FLOOR4_8);
        for(int i=0;i<AREA;i++) pixels[i]=tile[((i/WIDTH&63)<<6)+(i&63)];
        text(10,10,E1TEXT,(stage_tics-10)/3);
    } else intermission();
}
void overlays(void)
{
    if(!scene && automapactive)line(0,158,title[gamemap-1]);
    if(!scene && !players[0].health)line(65,121,"PRESS USE TO RESTART");
    if(alert) line(0,0,message);
    if(paused)pic(-1,12,L_M_PAUSE);
    if(menuactive) {
        if(!scene)memcpy(clean_bar,pixels+168*WIDTH,sizeof(clean_bar));
        show_menu();
    }
}
