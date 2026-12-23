#ifndef CASES_H
#define CASES_H
#include "common.h"
enum { TOTAL=3495009, CLOSE=316, TAKEN=157, ROWS=25, SETS=10 };
enum { REAL, NEARBY, ALL_ITEMS, HOT, SUCCESSES, NWORK };
static const char *const workname[NWORK]={"routes","near","items","miss","taken"};
static unsigned workcount[NWORK]={TOTAL,CLOSE,SETS*ROWS,0,TAKEN};
typedef struct { Thing *dst; Thing value; } Full;
typedef struct { Thing *dst; u32 state,tics; } Animation;
typedef struct { Globals g; unsigned start,count,first,nfull,anim,nanim; } Block;
typedef struct { Thing *t; Snapshot before; } Single;
typedef struct { Globals g; Thing t[ROWS]; Thing *order[ROWS]; } Chain;
static Single nearby[CLOSE],successes[TAKEN];
static Chain chain[SETS];
static Block *hot;
static Thing frozen[SLOTS];
static unsigned blocks=0,changes=0,anims=0;
static Block *blk;
static Animation *ani;
static Full *full;
static Thing **order;
static u16 *tags;
static unsigned original_base;
static inline void restore(Thing *t,const Snapshot *in){
    load_g(&in->g);copy_chunks(t,&in->t,5);
    __builtin_memcpy((byte*)t+80,(const byte*)&in->t+80,4);
}
static void save(Snapshot *out,const Thing *t){save_g(&out->g);out->t=*t;}
static void slide(void *p){
    u32 a;
    memcpy(&a,p,4);
    if(!a)return;
    require(a-original_base<0xe49000);
    a=a-original_base+(u32)arena;
    memcpy(p,&a,4);
}
static void slide_g(Globals *g){
    byte *p=(byte *)&g->p;
    slide(p+0x58);slide(p+0xbc);slide(p+0xc0);slide(p+0xd4);
    for(int j=0;j<8;j++)slide(g->audio+0x60+j*8);
}
static void slide_t(Thing *t){
    slide(&t->sector);slide(&t->info);slide(&t->state);
    slide((byte*)t+76);
}
static void read_bytes(FILE *f,void *dest,size_t len){require(fread(dest,len,1,f)==1);}
static FILE *open_calls(void){
    FILE *f=open_ok("calls.dat","rb");
    setvbuf(f,NULL,_IOFBF,1<<20);
    read_bytes(f,&original_base,4);
    return f;
}
static void prepare_chains(void){
    static const int skill[]={0,1,2,4,8};
    static const int limits[]={200,50,50,300};
    for(int k=0;k<SETS;k++){
        Chain *c=chain+k;
        Player *p=&c->g.p;
        p->level=1;p->skill=skill[k%5];p->points[0]=40;p->weapon=2;p->weapons=6;
        memcpy(p->limit,limits,sizeof(limits));
        p->x=1024.0f;p->y=-256.0f;p->z=32.0f;
        for(int j=0;j<ROWS;j++){
            Thing *t=c->t+j;
            t->kind=LOOKUP[j].type;
            t->flags=8|16|((k>=5 && (j==14||j==20))?128:0);
            t->x=p->x+j-12;t->y=p->y+4;t->z=p->z;t->state=(u32)HERE(0xdd2ad8);t->tics=1;
            c->order[j]=THINGS+j;
        }
    }
}
/* A block contains no second reference to a slot, no intermediate change
   to globals, and only its last call may succeed. Stage all its inputs before
   the call loop. Most changes only update animation state and tics. */
static inline void stage(const Block *b);
static void prepare(void){
    layout_check();
    FILE *f=open_calls();
    static Thing last[SLOTS];
    static unsigned seen[SLOTS];
    Globals globals;
    unsigned nnear=0,ntaken=0,capacity=16384;
    blk=calloc(60000,sizeof(*blk));
    order=malloc(TOTAL*sizeof(*order));tags=malloc(TOTAL*sizeof(*tags));
    ani=malloc(1800000*sizeof(*ani));full=malloc(capacity*sizeof(*full));
    require(blk&&order&&tags&&ani&&full);
    for(unsigned n=0;n<TOTAL;n++){
        u16 tag;
        read_bytes(f,&tag,sizeof(tag));
        unsigned slot=tag&4095;require(slot<SLOTS);
        Thing *dest=THINGS+slot,*prev=last+slot;
        order[n]=dest;tags[n]=tag;
        if(tag&MFLAG){read_bytes(f,&globals,sizeof(globals));slide_g(&globals);}
        if(!n)require((tag&MFLAG)&&(tag&TFLAG));
        if(n&&(tags[n-1]&TAKENFLAG))require(tag&MFLAG);
        if((tag&MFLAG)||seen[slot]==blocks){
            require(blocks<60000);
            blk[blocks++]=(Block){.g=globals,.start=n,.first=changes,.anim=anims};
        }
        Block *b=&blk[blocks-1];
        b->count++;
        if(tag&TFLAG){
            Thing value;
            read_bytes(f,&value,sizeof(value));slide_t(&value);
            if(seen[slot] && prev->state && !memcmp(&value,prev,24) &&
               !memcmp((byte*)&value+32,(byte*)prev+32,sizeof(Thing)-32)){
                require(anims<1800000);
                ani[anims++]=(Animation){dest,value.state,value.tics};b->nanim++;
            }else{
                if(changes==capacity){
                    capacity*=2;full=realloc(full,capacity*sizeof(*full));require(full);
                }
                full[changes++]=(Full){dest,value};b->nfull++;
            }
            *prev=value;
        }
        seen[slot]=blocks;
        require(prev->state && (prev->flags&8));
        if(tag&CLOSEFLAG){
            require(nnear<CLOSE);
            nearby[nnear++]=(Single){dest,{globals,*prev}};
        }
        if(tag&TAKENFLAG){
            require((tag&CLOSEFLAG)&&ntaken<TAKEN);successes[ntaken++]=nearby[nnear-1];
            prev->flags=prev->state=0;
        }
    }
    require(fgetc(f)==EOF && !ferror(f));fclose(f);
    require(nnear==CLOSE&&ntaken==TAKEN);
    prepare_chains();
    for(unsigned k=0;k<blocks;k++){
        Block *b=blk+k;
        if(hot&&hot->count>=b->count)continue;
        unsigned j=0;
        while(j<b->count&&!(tags[b->start+j]&CLOSEFLAG))j++;
        if(j==b->count)hot=b;
    }
    require(hot);
    workcount[HOT]=hot->count;
    for(Block *b=blk;b<=hot;b++)stage(b);
    memcpy(frozen,THINGS,sizeof(frozen));
    printf("Longest unchanged all-miss batch: %u calls starting at zero-based index %u.\n",hot->count,hot->start);
    printf("Trace: %d calls, %d close, %d picked up, %u batches, %u object copies, %u animations.\n",
        TOTAL,CLOSE,TAKEN,blocks,changes,anims);
    fflush(stdout);
}
static inline void stage(const Block *b){
    load_g(&b->g);
    const Full *copy=full+b->first;
    for(unsigned j=0;j<b->nfull;j++)*copy[j].dst=copy[j].value;
    const Animation *a=ani+b->anim;
    for(unsigned j=0;j<b->nanim;j++){
        a[j].dst->state=a[j].state;a[j].dst->tics=a[j].tics;
    }
}
static inline void start_chain(const Chain *c){
    load_g(&c->g);
    memcpy(THINGS,c->t,sizeof(c->t));
}
static void run_batches(int work,Batch batch,unsigned repeats){
    if(work==REAL){
        for(unsigned i=0;i<repeats;i++)for(unsigned k=0;k<blocks;k++){
            Block *b=blk+k;
            stage(b);
            batch(order+b->start,b->count);
        }
    }else if(work==NEARBY||work==SUCCESSES){
        Single *first=work==NEARBY?nearby:successes;
        unsigned count=workcount[work];
        for(unsigned i=0;i<repeats;i++)for(unsigned k=0;k<count;k++){
            Single *s=first+k;
            restore(s->t,&s->before);batch(&s->t,1);
        }
    }else if(work==HOT){
        load_g(&hot->g);memcpy(THINGS,frozen,sizeof(frozen));
        for(unsigned i=0;i<repeats;i++)batch(order+hot->start,hot->count);
    }else{
        for(unsigned i=0;i<repeats;i++)for(int k=0;k<SETS;k++){
            Chain *c=chain+k;
            start_chain(c);batch(c->order,ROWS);
        }
    }
}
#endif
