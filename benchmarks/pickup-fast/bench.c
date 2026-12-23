#define _WIN32_WINNT 0x0a00
#include "cases.h"
#include "sample.h"

enum { METHODS=VCOUNT+1+NADAPT };
typedef struct { const char *name,*abi; Batch batch; unsigned loops[NWORK]; } Method;
static Method test[METHODS];
static unsigned rng=0x3afe2b70u;
static unsigned random32(void){
    rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;
}
static void shuffle(int *seq,int n){
    for(int j=0;j<n;j++)seq[j]=j;
    for(int j=n-1;j>0;j--){
        int k=random32()%(j+1);
        int swap=seq[j];seq[j]=seq[k];seq[k]=swap;
    }
}
static unsigned calibrate(int w,Batch b,double target){
    unsigned n=w==REAL?1:500;
    for(;;){
        U64 start=now();
        run_batches(w,b,n);
        double elapsed=(double)(now()-start)/hz;
        if(elapsed>=0.018){
            unsigned reps=(unsigned)(target*n/elapsed+0.5);
            return reps?reps:1;
        }
        n*=2;
    }
}
static int record(FILE *f,int w,int round,int position,int a,int attempt){
    Method *m=test+a;
    unsigned reps=m->loops[w];
    U64 calls=(U64)reps*workcount[w];
    Reading x,y;
    /* Touch the selected routine before each window, outside all counters. */
    run_batches(w,m->batch,w==REAL?1:reps/35+1);
    counters_start(&x);
    run_batches(w,m->batch,reps);
    counters_end(&y);
    require(GetCurrentProcessorNumber()==CPU);
    U64 tsc=y.tsc-x.tsc,thread=y.thread-x.thread;
    U64 ce=y.cenergy-x.cenergy,pe=y.penergy-x.penergy;
    U64 ct=y.ctime-x.ctime,pt=y.ptime-x.ptime;
    U64 num=y.freq.FirstValue-x.freq.FirstValue;
    u32 den=(u32)y.freq.SecondValue-(u32)x.freq.SecondValue;
    U64 idle=y.sib.FirstValue-x.sib.FirstValue,wall=y.sib.SecondValue-x.sib.SecondValue;
    double s=(double)(y.qpc-x.qpc)/hz;
    double duty=(double)thread/tsc,frequency=(double)num/den;
    double sib=1.0-(double)idle/wall;
    int ok=duty>=0.97&&duty<=1.005&&frequency>3000&&frequency<5600&&sib<0.12
        &&ce>0&&pe>0&&ce<s*6e9&&pe<s*60e9&&ct>=s*0.995e7&&ct<=s*1.005e7&&pt>=s*0.995e7&&pt<=s*1.005e7;
    fprintf(f,"%d,%s,%d,%s,%s,%d,%d,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%lu,%llu,%llu,%.9f,%.6f,%.6f,%.4f\n",
        round,workname[w],position,m->name,m->abi,attempt,ok,calls,y.qpc-x.qpc,hz,tsc,thread,
        ce,ct,pe,pt,num,(unsigned long)den,idle,wall,s,duty,sib,frequency);
    fflush(f);return ok;
}
int main(int argc,char **argv){
    require(argc==2);
    int dry=!strcmp(argv[1],"dry"),pilot=!strcmp(argv[1],"pilot"),repeat=!strcmp(argv[1],"repeat");
    require(dry||pilot||repeat||!strcmp(argv[1],"measure"));
    begin_counters(!dry);
    prepare();
    for(int i=0;i<=VCOUNT;i++)test[i]=(Method){versions[i].name,"game",versions[i].batch,{0}};
    for(int i=1;i<=NADAPT;i++)test[VCOUNT+i]=(Method){versions[i].name,"direct",versions[i].direct,{0}};
    double target=pilot||dry?0.12:0.24;
    int rounds=pilot||dry?1:repeat?METHODS:2*METHODS;
    if(repeat)rng=0x6ab21473;
    printf("LP %d (physical core %d), %d rounds, %d methods, %.3fs target.\n",CPU,CORE,rounds,METHODS,target);
    for(int k=0;k<15;k++)run_batches(REAL,versions[0].batch,1);
    for(int w=0;w<NWORK;w++)for(int a=0;a<METHODS;a++){
        test[a].loops[w]=calibrate(w,test[a].batch,target);
        if(dry)printf("%s %s %s: %u iterations\n",workname[w],test[a].name,test[a].abi,test[a].loops[w]);
    }
    if(dry)return 0;
    FILE *f=open_ok(pilot?"pilot.csv":repeat?"repeat.csv":METHODS==14?"standard.csv":"confirmed.csv","w");
    fprintf(f,"round,work,position,name,abi,attempt,ok,calls,qpc,qpf,tsc,thread,core_pwh,core_100ns,package_pwh,package_100ns,frequency_num,frequency_den,sib_idle,sib_wall,seconds,duty,sibling,mhz\n");
    int map[NWORK][METHODS],row[NWORK][METHODS],which[NWORK];
    int retries=0,missing=0;
    U64 start=now();
    for(int r=0;r<rounds;r++){
        shuffle(which,NWORK);
        if(r%METHODS==0)for(int j=0;j<NWORK;j++){
            shuffle(map[j],METHODS);shuffle(row[j],METHODS);
        }
        for(int j=0;j<NWORK;j++){
            int w=which[j];
            for(int pos=0;pos<METHODS;pos++){
                /* Balanced crossover order for even numbers of methods. */
                int a=map[w][(row[w][r%METHODS]+(pos&1?(pos+1)/2:METHODS-pos/2))%METHODS];
                int ok=0;
                for(int attempt=1;attempt<=5;attempt++){
                    if((ok=record(f,w,r,pos,a,attempt)))break;
                    retries++;
                }
                if(!ok)missing++;
            }
        }
        printf("Round %d/%d, %.1fs elapsed, %d retries, %d missing.\n",r+1,rounds,(double)(now()-start)/hz,retries,missing);
        fflush(stdout);
    }
    fclose(f);end_counters();return 0;
}
