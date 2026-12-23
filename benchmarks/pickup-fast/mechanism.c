/* Independent, balanced test of saving registers and laying out the exit.
   Use the exact same counters, quality filters, drivers and staged inputs. */
#define main all_workloads
#include "bench.c"
#undef main
int main(int argc,char **argv){
    require(argc==2&&VCOUNT==19);
    int collect=!strcmp(argv[1],"collect");
    require(collect||!strcmp(argv[1],"compare"));
    const int distance[]={0,8,9,10,11,12,13,VCOUNT};
    const int pickup[]={7,8,9,14,15,16,17,18};
    const int *ids=collect?pickup:distance;
    const int set[]={REAL,HOT,NEARBY,SUCCESSES,ALL_ITEMS};
    enum { N=8, ROUNDS=24 };
    const int K=collect?5:2;
    rng=collect?0x91437f09:0x1c91d453;
    begin_counters(1);prepare();
    for(int i=0;i<15;i++)run_batches(REAL,versions[0].batch,1);
    for(int a=0;a<N;a++){
        Version v=versions[ids[a]];
        test[a]=(Method){v.name,"game",v.batch,{0}};
        for(int j=0;j<K;j++)test[a].loops[set[j]]=calibrate(set[j],v.batch,.24);
    }
    FILE *f=open_ok(collect?"collect.csv":"mechanism.csv","w");
    fprintf(f,"round,work,position,name,abi,attempt,ok,calls,qpc,qpf,tsc,thread,core_pwh,core_100ns,package_pwh,package_100ns,frequency_num,frequency_den,sib_idle,sib_wall,seconds,duty,sibling,mhz\n");
    int order[K],map[K][N],row[K][N],missed=0,retries=0;
    for(int r=0;r<ROUNDS;r++){
        shuffle(order,K);
        if(!(r%N))for(int j=0;j<K;j++){shuffle(map[j],N);shuffle(row[j],N);}
        for(int j=0;j<K;j++){
            int w=order[j];
            for(int pos=0;pos<N;pos++){
                int a=map[w][(row[w][r%N]+(pos&1?(pos+1)/2:N-pos/2))%N];
                int ok=0;
                for(int attempt=1;attempt<=5;attempt++){
                    if((ok=record(f,set[w],r,pos,a,attempt)))break;
                    retries++;
                }
                if(!ok)missed++;
            }
        }
        printf("Round %d/%d, %d retries, %d missing.\n",r+1,ROUNDS,retries,missed);
        fflush(stdout);
    }
    fclose(f);end_counters();return 0;
}
