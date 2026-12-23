#ifndef COMMON_H
#define COMMON_H
#include "layout.h"
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
#include <emmintrin.h>

typedef void (*Proc)(void);
typedef void (*Batch)(Thing **,unsigned);
void call_one(Proc fn,Thing *t);
void original(void);
typedef struct { const char *name; Proc entry; Batch batch; Proc body; void *adapter; Batch direct; } Version;
#include "versions.h"
int _fltused=1;
#define require(a) do{ if(!(a)){fprintf(stderr,"Check failed at %s:%d: %s\n",__FILE__,__LINE__,#a);exit(3);} }while(0)
#define MFLAG 0x8000
#define TFLAG 0x4000
#define CLOSEFLAG 0x2000
#define TAKENFLAG 0x1000
enum { SLOTS=768, CHANNEL_BYTES=160 };
typedef struct { Player p; byte audio[CHANNEL_BYTES]; u32 mute; } Globals;
typedef struct { Globals g; Thing t; } Snapshot;
static __attribute__((always_inline)) inline void copy_chunks(void *d,const void *s,int chunks){
    #pragma GCC unroll 16
    for(int i=0;i<chunks;i++)
        _mm_storeu_si128((__m128i_u*)((byte*)d+16*i),_mm_loadu_si128((const __m128i_u*)((const byte*)s+16*i)));
}
static __attribute__((always_inline)) inline void load_g(const Globals *a){
    copy_chunks(PLAYER,&a->p,16);copy_chunks(CHANNELS,a->audio,10);MUTE=a->mute;
}
static void save_g(Globals *a){
    memcpy(&a->p,PLAYER,sizeof(Player));memcpy(a->audio,CHANNELS,CHANNEL_BYTES);a->mute=MUTE;
}
static void layout_check(void){
    require(sizeof(void*)==4 && sizeof(Globals)==420 && sizeof(Snapshot)==504);
    require((uintptr_t)original==(uintptr_t)HERE(0x4022d3));
    require(offsetof(Player,points)==8 && offsetof(Player,x)==0x4c && offsetof(Player,z)==0x60);
    require(offsetof(Player,weapon_tics)==0xf4 && offsetof(Player,pending)==0xcc);
    require(offsetof(Player,keys)==0x7c && offsetof(Player,message)==0xd4 && offsetof(Player,flash)==0xa0);
    require(offsetof(Thing,flags)==36 && offsetof(Thing,kind)==40 && offsetof(Thing,state)==24);
    require(LOOKUP[0].type==2014 && LOOKUP[24].type==8 && BACKPACK[3]==20);
    require(REACH2==1296.0f && ZHIGH==56.0f && ZLOW==-8.0f);
    require(*(u32*)SAMPLE_POINTERS[0]==2231 && *(u32*)SAMPLE_POINTERS[1]==7896 && *(u32*)SAMPLE_POINTERS[2]==5843);
}
static FILE *open_ok(const char *name,const char *mode){FILE *f=fopen(name,mode);require(f);return f;}
static int between_xy(const Thing *t){
    float x=t->x-PLAYER->x,y=t->y-PLAYER->y;
    return !(x*x+y*y>REACH2);
}
#endif
