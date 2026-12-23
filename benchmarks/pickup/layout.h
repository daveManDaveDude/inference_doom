/* Same 32-bit addresses, offsets and little-endian data in each implementation. */
#ifndef PICKUP_LAYOUT_H
#define PICKUP_LAYOUT_H
typedef unsigned char byte;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed int i32;
#if defined(_MSC_VER) && !defined(__clang__)
#define FAST __fastcall
#define SOUNDNAME ms_sound
#define SOUNDABI __fastcall
#else
#define FAST __attribute__((fastcall))
#define SOUNDNAME engine_sound
#define SOUNDABI __attribute__((regparm(1)))
#endif

/* Offsets from 0x500100. Keep holes so that every unconsumed byte is testable. */
typedef struct {
    int level,skill,points[2],armor_type;
    u32 weapons;
    int weapon;
    u32 pack;
    int ammo[4],limit[4];
    byte pad40[12];
    float x,y;
    byte pad54[12];
    float z;
    byte pad64[24];
    u32 keys;
    int kills,items;
    byte pad88[24];
    int flash;
    int powers[4];
    byte padb4[24];
    int pending;
    u32 padd0,message;
    int message_tics;
    byte paddc[24];
    int weapon_tics;
    byte padf8[8];
} Player;
typedef struct {
    float x,y,z;
    u32 angle,sector,info,state,tics,hp,flags,kind;
    byte tail[40];
} Thing;
typedef struct { u16 type; byte amount, target; } Item;
/* The Windows loader applies exactly the same slide to every address. */
extern byte arena[];
#define HERE(a) (arena+((a)-0x400000u))
#define PLAYER ((Player *)HERE(0x500100u))
#define THINGS ((Thing *)HERE(0x560000u))
#define LOOKUP ((const Item *)HERE(0x400290u))
#define BACKPACK ((const byte *)HERE(0x4002f4u))
#define SAMPLE_POINTERS ((const u32 *)HERE(0xa00208u))
#define MESSAGE_BASE ((u32)HERE(0xa02000u))
#define REACH2 (*(const float *)HERE(0xa00070u))
#define ZHIGH (*(const float *)HERE(0xa00044u))
#define ZLOW (*(const float *)HERE(0xa00088u))
#define MUTE (*(u32 *)HERE(0x500018u))
#define CHANNELS HERE(0x570500u)
#define CHECK_SIZE(T,n) typedef char size_##T[sizeof(T)==n?1:-1]
CHECK_SIZE(Thing,84);
CHECK_SIZE(Player,256);
CHECK_SIZE(Item,4);
CHECK_SIZE(u32,4);
CHECK_SIZE(i32,4);
#endif
