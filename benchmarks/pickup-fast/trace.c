#include "cases.h"
#undef near
#undef far

void step_call(Proc,Thing *),step_end(void);
void sound(void) __asm__("_engine_sound");
void bridge(void) __asm__("@ms_sound@4");
typedef struct {unsigned count,adapter,bridge,sound;} Counts;
static volatile u32 addr[1024],used,active;
static FILE *records;
static LONG WINAPI observe(EXCEPTION_POINTERS *info){
    if(!active || info->ExceptionRecord->ExceptionCode!=EXCEPTION_SINGLE_STEP)
        return EXCEPTION_CONTINUE_SEARCH;
    CONTEXT *ctx=info->ContextRecord;
    if(ctx->Eip==(u32)step_end){
        ctx->EFlags&=~0x100;
        active=0;
    }else{
        if(used>=1024)return EXCEPTION_CONTINUE_SEARCH;
        addr[used++]=ctx->Eip;
        ctx->EFlags|=0x100;
    }
    return EXCEPTION_CONTINUE_EXECUTION;
}
static Counts step(int v,int direct,Thing *t){
    Proc target=direct?versions[v].body:versions[v].entry;
    active=1;used=0;step_call(target,t);
    require(!active && used>0 && addr[0]==(u32)target);
    Counts counts={.count=used};
    for(unsigned j=0;j<used;j++){
        u32 x=addr[j];
        if(x-(u32)sound<44)counts.sound++;
        else if(x-(u32)bridge<7)counts.bridge++;
        else if(versions[v].adapter&&x-(u32)versions[v].entry<10)counts.adapter++;
        else if(!v)require(x-(u32)original<422);
        else if(v>=9 && v<VCOUNT)require(x-(u32)versions[v].body<422);
        else if(v<VCOUNT)require(x-((u32)versions[v].body&~65535u)<2048);
    }
    if(v<VCOUNT)require(counts.adapter==(!versions[v].adapter||direct?0:5));
    return counts;
}
static Counts one(int v,Thing *t,const Snapshot *s,const char *group,int id,int write_row){
    Snapshot ref,out;
    restore(t,s);call_one(original,t);save(&ref,t);
    restore(t,s);
    Counts c=step(v,0,t);save(&out,t);
    require(!memcmp(&out,&ref,sizeof(out)));
    if(versions[v].adapter){
        restore(t,s);
        Counts d=step(v,1,t);save(&out,t);
        require(!memcmp(&out,&ref,sizeof(out)));
        require(d.count+c.adapter==c.count&&d.bridge==c.bridge&&d.sound==c.sound);
    }
    require((!out.t.state)==(c.sound!=0));
    if(write_row)fprintf(records,"%s,%s,%d,%u,%u,%u,%u,%u,%u\n",versions[v].name,group,id,t->kind,
        !out.t.state,c.count,c.adapter,c.bridge,c.sound);
    return c;
}
int main(void){
    prepare();
    PVOID h=AddVectoredExceptionHandler(1,observe);require(h);
    require(step(VCOUNT,0,THINGS).count==1);
    records=open_ok("instructions.csv","w");
    fprintf(records,"name,group,index,kind,taken,instructions,entry_adapter,sound_bridge,sound\n");
    for(int v=0;v<VCOUNT;v++){
        unsigned far=0,near=0,all=0,nsamples=0;
        Snapshot in;
        for(unsigned k=0;k<blocks;k++){
            Block *b=blk+k;
            stage(b);
            if(k%257)continue;
            for(unsigned j=0;j<b->count;j++){
                unsigned n=b->start+j;
                if(tags[n]&CLOSEFLAG)continue;
                Thing *t=order[n];save(&in,t);
                Counts c=one(v,t,&in,"far",n,1);
                require(!far||c.count==far);far=c.count;
                ++nsamples;break;
            }
        }
        require(nsamples>=150&&far&&(!v?far==13:1));
        for(int j=0;j<CLOSE;j++)near+=one(v,nearby[j].t,&nearby[j].before,"near",j,1).count;
        for(int k=0;k<SETS;k++){
            start_chain(&chain[k]);
            for(int j=0;j<ROWS;j++){
                save(&in,THINGS+j);
                all+=one(v,THINGS+j,&in,"items",k*ROWS+j,1).count;
                require(THINGS[j].state==0);
            }
        }
        printf("%-10s far[%u]=%u, routes %u, close %u, items %u\n",versions[v].name,nsamples,far,far*(TOTAL-CLOSE)+near,near,all);
        fflush(stdout);
    }
    fclose(records);require(RemoveVectoredExceptionHandler(h));return 0;
}
