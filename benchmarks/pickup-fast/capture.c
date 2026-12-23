/* Record the arguments actually seen during the three v2.2.0 replays.
   Optional in-memory rendering. No game file or pickup bytes are modified. */
#include "common.h"
#include <bcrypt.h>
void start_level(void),take_turn(void),audio_frame(void),picture(void);
static Proc selected;
static FILE *trace;
static Globals prior;
static Thing prev_thing[SLOTS];
static int refresh=1;
static unsigned long long ncalls,nclose,ntaken,nstate,nthing;
static void writebuf(const void *p,size_t n) {require(fwrite(p,n,1,trace)==1);}
void log_pickup(Thing *t){
    if(!trace){ncalls++;call_one(selected,t);ntaken+=!t->state;return;}
    const unsigned idx=t-THINGS;
    require(idx<SLOTS && t->state && (t->flags&8));
    u16 tag=idx;
    ++ncalls;
    if(refresh||memcmp(PLAYER,&prior.p,sizeof(Player))||MUTE!=prior.mute||memcmp(CHANNELS,prior.audio,CHANNEL_BYTES)){
        save_g(&prior); tag|=MFLAG; nstate++; refresh=0;
    }
    if(memcmp(t,&prev_thing[idx],sizeof(*t))){prev_thing[idx]=*t;tag|=TFLAG;nthing++;}
    if(between_xy(t)){nclose++;tag|=CLOSEFLAG;}
    call_one(selected,t);
    if(!t->state){
        require((tag&CLOSEFLAG) && !t->flags);
        refresh=1;
        ntaken++;
        tag|=TAKENFLAG;
    }
    writebuf(&tag,sizeof(tag));
    if(tag&MFLAG)writebuf(&prior,sizeof(prior));
    if(tag&TFLAG)writebuf(prev_thing+idx,sizeof(*t));
    if(tag&TAKENFLAG)prev_thing[idx].state=0;
}
int main(int argc,char **argv){
    layout_check();
    require(argc==3||(argc==4&&!strcmp(argv[3],"pixels")));
    const int pixels=argc==4;
    BCRYPT_ALG_HANDLE alg=NULL;
    BCRYPT_HASH_HANDLE hash=NULL;
    FILE *hashes=NULL;
    if(pixels){
        require(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,NULL,0)==0);
        hashes=open_ok("framehash.dat","wb");
    }
    int v=atoi(argv[1]);
    require(v>=0&&v<VCOUNT);
    selected=versions[v].entry;
    if(v==0&&!pixels){trace=open_ok("calls.dat","wb");setvbuf(trace,NULL,_IOFBF,1<<20);u32 base=(u32)arena;writebuf(&base,4);}
    FILE *input=open_ok(argv[2],"rb");
    FILE *states=open_ok("state.dat","wb");
    FILE *pcm=open_ok("sound.dat","wb");
    u32 header[3],cmd[2],s[32];
    byte *offsets=HERE(0x400382);
    u32 *game=(u32*)HERE(0x500000);
    for(int r=0;r<3;r++){
        if(pixels)require(BCryptCreateHash(alg,&hash,NULL,0,NULL,0,0)==0);
        require(fread(header,sizeof(header),1,input)==1);
        memset(game,0,0x500000);
        memset(prev_thing,0,sizeof(prev_thing));
        refresh=1;
        game[4]=2;
        PLAYER->level=header[0];
        PLAYER->skill=header[1];
        start_level();
        for(unsigned idx=0;idx<header[2];idx++){
            require(fread(cmd,sizeof(cmd),1,input)==1);
            game[0]=cmd[0];game[2]=cmd[1];
            take_turn();
            for(int i=0;i<32;i++)s[i]=game[offsets[i]];
            require(fwrite(s,128,1,states)==1);
            audio_frame();
            require(fwrite(HERE(0x571000),630,1,pcm)==1);
            if(pixels){
                picture();
                require(BCryptHashData(hash,HERE(0x650000),320*200*4,0)==0);
            }
        }
        if(pixels){
            byte digest[32];
            require(BCryptFinishHash(hash,digest,sizeof(digest),0)==0);
            require(BCryptDestroyHash(hash)==0);
            require(fwrite(digest,sizeof(digest),1,hashes)==1);
        }
        printf("%s route %d, %u ticks, end E1M%d hp %d. Cumulative calls %llu, taken %llu",
            versions[v].name,r,header[2],PLAYER->level,PLAYER->points[0],ncalls,ntaken);
        if(trace)printf(", within XY %llu, state records %llu, object records %llu",nclose,nstate,nthing);
        puts("");
    }
    require(fgetc(input)==EOF);
    require(ncalls==3495009 && ntaken==157 && (!trace||nclose==316));
    fclose(input);fclose(states);fclose(pcm);
    if(trace)fclose(trace);
    if(pixels){fclose(hashes);require(BCryptCloseAlgorithmProvider(alg,0)==0);}
    return 0;
}
