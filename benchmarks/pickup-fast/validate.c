#include "cases.h"
#include <math.h>
int verify_call(Proc fn,Thing *t);

static unsigned replayed,edges,collected;
static unsigned rand_x=0x49965d27;
static u32 draw(void){
    rand_x^=rand_x<<13;rand_x^=rand_x>>17;rand_x^=rand_x<<5;return rand_x;
}
static void same(const Snapshot *a,const Snapshot *b,const char *which,unsigned n){
    if(!memcmp(a,b,sizeof(*a)))return;
    for(unsigned j=0;j<sizeof(*a);j++)if(((byte*)a)[j]!=((byte*)b)[j]){
        fprintf(stderr,"Mismatch in %s on input %u, first byte %u: expected %02x, got %02x\n",which,n,j,((byte*)a)[j],((byte*)b)[j]);
        exit(4);
    }
}
static int check_one(Thing *t,unsigned n,int edge){
    Snapshot before,answer,out;
    save(&before,t);
    require(verify_call(original,t));save(&answer,t);
    for(int v=1;v<VCOUNT;v++){
        restore(t,&before);
        if(!verify_call(versions[v].entry,t)){
            fprintf(stderr,"Register mismatch in %s on input %u\n",versions[v].name,n);exit(5);
        }
        save(&out,t);
        same(&answer,&out,versions[v].name,n);
        if(edge || !answer.t.state || !(n%211)){
            restore(t,&before);
            versions[v].direct(&t,1);save(&out,t);
            same(&answer,&out,versions[v].name,n);
        }
    }
    if(!t->state){require(!t->flags);return 1;}
    same(&before,&answer,"rejection",n);
    return 0;
}
/* An independent serial reconstruction checks the state presented to each
   invocation by the timed batch staging code, including unchanged bytes. */
static void real_cases(void){
    for(int v=0;v<VCOUNT;v++)for(int direct=0;direct<=1;direct++){
        run_batches(HOT,direct?versions[v].direct:versions[v].batch,10);
        Globals g;save_g(&g);
        require(!memcmp(&g,&hot->g,sizeof(g))&&!memcmp(frozen,THINGS,sizeof(frozen)));
    }
    FILE *src=open_calls();
    Snapshot serial={0},input;
    static Thing prev[SLOTS];
    unsigned ci=0;
    for(unsigned i=0;i<blocks;i++){
        Block *b=blk+i;
        stage(b);
        for(unsigned j=0;j<b->count;j++){
            unsigned n=b->start+j;
            u16 tag;read_bytes(src,&tag,2);require(tag==tags[n]);
            unsigned slot=tag&4095;
            if(tag&MFLAG){read_bytes(src,&serial.g,sizeof(Globals));slide_g(&serial.g);}
            if(tag&TFLAG){read_bytes(src,prev+slot,sizeof(Thing));slide_t(prev+slot);}
            serial.t=prev[slot];
            Thing *t=order[n];
            require(t==THINGS+slot && !!(tag&CLOSEFLAG)==between_xy(t));
            if(b==hot)require(!memcmp(t,frozen+slot,sizeof(*t))&&!(tag&CLOSEFLAG));
            save(&input,t);same(&serial,&input,"staged trace",n);
            require(isfinite(t->x)&&isfinite(t->y)&&isfinite(PLAYER->x)&&isfinite(PLAYER->y));
            if(tag&CLOSEFLAG){require(nearby[ci].t==t);same(&input,&nearby[ci++].before,"near",n);}
            int taken=check_one(t,n,0);
            require(taken==!!(tag&TAKENFLAG)&&(!taken||j+1==b->count));
            if(taken){require(successes[collected].t==t);same(&input,&successes[collected].before,"taken",n);}
            replayed++;collected+=taken;
        }
    }
    require(replayed==TOTAL&&ci==CLOSE&&collected==TAKEN&&fgetc(src)==EOF);
    fclose(src);
    printf("Exact 504-byte input and output snapshots matched for %u replay calls, %u accepted.\n",replayed,collected);
}
static void chains(void){
    for(int k=0;k<SETS;k++){
        Chain *c=&chain[k];
        start_chain(c);
        for(int j=0;j<ROWS;j++)require(check_one(THINGS+j,k*ROWS+j,1));
        require(PLAYER->items==ROWS);
        Globals final,check;
        save_g(&final);
        for(int v=0;v<VCOUNT;v++)for(int direct=0;direct<=1;direct++){
            start_chain(c);
            (direct?versions[v].direct:versions[v].batch)(c->order,ROWS);
            save_g(&check);
            require(!memcmp(&final,&check,sizeof(check)));
            for(int j=0;j<ROWS;j++)require(!THINGS[j].state&&!THINGS[j].flags);
        }
    }
    printf("All %d balanced cases accepted and matched with both calling conventions.\n",SETS*ROWS);
}
static void boundaries(void){
    const float range[][3]={{0,0,0},{36,0,0},{-36,0,0},{0,36,56},{0,0,-8},
        {nextafterf(36.0f,0.0f),0,0},{nextafterf(36.0f,INFINITY),0,0},
        {0,0,nextafterf(-8.0f,-INFINITY)},{0,0,nextafterf(-8.0f,0.0f)},
        {0,0,nextafterf(56.0f,0.0f)},{0,0,nextafterf(56.0f,INFINITY)},
        {NAN,0,0},{0,0,NAN},{1,INFINITY,0},{0,0,-INFINITY},{-17,19,3}};
    const int points[]={0,1,50,98,99,100,101,150,199,200};
    unsigned yes=0;
    for(int i=0;i<28;i++)for(int s=0;s<5;s++)for(int h=0;h<1024;h++){
        unsigned slot=draw()%SLOTS;
        Thing *t=THINGS+slot;
        Snapshot test;
        for(unsigned j=0;j<sizeof(test);j++)((byte*)&test)[j]=(byte)draw();
        Player *p=&test.g.p;
        Thing *q=&test.t;
        p->x=p->y=p->z=0;
        p->skill=chain[s].g.p.skill;
        p->points[0]=points[draw()%10];p->points[1]=points[draw()%10];
        p->armor_type=draw()%3;p->weapons=6|(draw()&120);p->pack=draw()&1;
        p->keys=draw()&7;p->items=draw()%500;
        for(int j=0;j<4;j++){
            int max=chain[s].g.p.limit[j]*(p->pack?2:1);
            p->limit[j]=max;
            p->ammo[j]=(int[]){0,1,max-1,max,max+1,(int)(draw()%max)}[draw()%6];
        }
        const float *r=range[h<512?h%16:0];
        q->x=r[0];q->y=r[1];q->z=r[2];
        q->flags=8|(draw()&(16|128|256));q->state|=1;
        q->kind=(i<ROWS)?LOOKUP[i].type:(i==25?0u:i==26?0x10000u+LOOKUP[h%25].type:65535u);
        test.g.mute=draw()&1;*(u32*)(test.g.audio+8)=draw()&7;
        restore(t,&test);
        yes+=check_one(t,edges++,1);
    }
    printf("%u deterministic edge cases matched, including %u accepted.\n",edges,yes);
}
/* Exercise the 16-bit lookup shortcut with all possible low words. Give
   the low-word hits a nonzero high word as well. The generator never
   advances the timed lists and touches no release files. */
static void identifiers(void){
    Thing *t=THINGS;
    start_chain(&chain[0]);
    Snapshot in;
    save(&in,t);
    in.t.x=in.g.p.x;in.t.y=in.g.p.y;in.t.z=in.g.p.z;
    in.g.p.points[0]=33;in.g.p.points[1]=0;
    int accepted=0;
    for(unsigned i=0;i<65536;i++){
        in.t.kind=i;restore(t,&in);accepted+=check_one(t,i,1);
        in.t.kind=i|0xffff0000u;restore(t,&in);require(!check_one(t,i,1));
    }
    require(accepted==25);
    printf("All 65536 low item IDs and 65536 high-word aliases matched. Exactly 25 accepted.\n");
}
int main(void){
    prepare();real_cases();chains();boundaries();identifiers();
    printf("All seven general-purpose register sentinels survived every game-compatible call.\n");
    return 0;
}
