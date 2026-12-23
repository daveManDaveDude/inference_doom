#ifndef BENCH_SAMPLE_H
#define BENCH_SAMPLE_H
#include <pdh.h>
#include <pdhmsg.h>
#include <intrin.h>
#include "meter.h"
enum { CORE=6, CPU=12, SIB=13 };
typedef unsigned long long U64;
static Meter core,pkg;
static PDH_HQUERY pdhq;
static PDH_HCOUNTER freq,sibling;
static U64 hz;
static U64 now(void){
    LARGE_INTEGER q;QueryPerformanceCounter(&q);return q.QuadPart;
}
static void begin_counters(int measure){
    SYSTEM_LOGICAL_PROCESSOR_INFORMATION cpus[128];DWORD bytes=sizeof(cpus);
    require(GetLogicalProcessorInformation(cpus,&bytes));
    int ordinal=0,confirmed=0;
    for(unsigned i=0;i<bytes/sizeof(*cpus);i++)if(cpus[i].Relationship==RelationProcessorCore){
        if(ordinal++==CORE&&cpus[i].ProcessorMask==(1u<<CPU|1u<<SIB))confirmed=1;
    }
    require(confirmed);
    require(SetThreadAffinityMask(GetCurrentThread(),1u<<CPU));
    require(GetCurrentProcessorNumber()==CPU);
    LARGE_INTEGER f;require(QueryPerformanceFrequency(&f));hz=f.QuadPart;
    if(!measure)return;
    require(energy_open(&core,0,CORE)&&energy_open(&pkg,0,-1));
    require(!PdhOpenQueryW(NULL,0,&pdhq));
    require(!PdhAddEnglishCounterW(pdhq,L"\\Processor Information(0,12)\\Actual Frequency",0,&freq));
    require(!PdhAddEnglishCounterW(pdhq,L"\\Processor Information(0,13)\\% Processor Time",0,&sibling));
    require(!PdhCollectQueryData(pdhq));
}
static void end_counters(void){
    PdhCloseQuery(pdhq);CloseHandle(pkg.dev);CloseHandle(core.dev);
}
typedef struct { U64 qpc,thread,tsc,cenergy,ctime,penergy,ptime; PDH_RAW_COUNTER freq,sib; } Reading;
static void broad(Reading *r){
    require(!PdhCollectQueryData(pdhq));
    require(!PdhGetRawCounterValue(freq,NULL,&r->freq));
    require(!PdhGetRawCounterValue(sibling,NULL,&r->sib));
}
static void meter_read(Meter *m,int index,U64 *energy,U64 *ts){
    uint64_t buffer[32][2];
    require(energy_sample(m,buffer));
    *energy=buffer[index][0];*ts=buffer[index][1];
}
static void counters_start(Reading *r){
    broad(r);
    meter_read(&pkg,pkg.package,&r->penergy,&r->ptime);
    meter_read(&core,core.core[CORE],&r->cenergy,&r->ctime);
    require(QueryThreadCycleTime(GetCurrentThread(),&r->thread));
    r->qpc=now();_mm_lfence();r->tsc=__rdtsc();_mm_lfence();
}
static void counters_end(Reading *r){
    _mm_lfence();r->tsc=__rdtsc();_mm_lfence();r->qpc=now();
    require(QueryThreadCycleTime(GetCurrentThread(),&r->thread));
    meter_read(&core,core.core[CORE],&r->cenergy,&r->ctime);
    meter_read(&pkg,pkg.package,&r->penergy,&r->ptime);
    broad(r);
}
#endif
