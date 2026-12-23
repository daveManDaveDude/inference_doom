// Windows Energy Metering Interface, version 2. Only read operations.
#ifndef BENCH_METER_H
#define BENCH_METER_H
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <setupapi.h>
#include <initguid.h>
#include <emi.h>
#include <wchar.h>

typedef struct {
    HANDLE dev;
    int channels;
    int package;
    int core[16];
} Meter;
static int emi_read(HANDLE f,DWORD req,void *dest,DWORD limit){
    DWORD n=0;
    return DeviceIoControl(f,req,NULL,0,dest,limit,&n,NULL)?(int)n:0;
}
static int energy_open(Meter *m,int verbose,int wanted){
    memset(m,0xff,sizeof(*m));
    HDEVINFO devs=SetupDiGetClassDevsW(&GUID_DEVICE_ENERGY_METER,NULL,NULL,DIGCF_DEVICEINTERFACE|DIGCF_PRESENT);
    if(devs==INVALID_HANDLE_VALUE){if(verbose)printf("No energy class: %lu\n",GetLastError());return 0;}
    SP_DEVICE_INTERFACE_DATA it={.cbSize=sizeof(it)};
    for(int i=0;SetupDiEnumDeviceInterfaces(devs,NULL,&GUID_DEVICE_ENERGY_METER,i,&it);i++) {
        BYTE buf[4096]={0};
        SP_DEVICE_INTERFACE_DETAIL_DATA_W *path=(void*)buf;
        path->cbSize=sizeof(*path);
        if(!SetupDiGetDeviceInterfaceDetailW(devs,&it,path,sizeof(buf),NULL,NULL))continue;
        HANDLE f=CreateFileW(path->DevicePath,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,NULL,OPEN_EXISTING,0,NULL);
        if(f==INVALID_HANDLE_VALUE){if(verbose)printf("Energy meter read access failed: %lu\n",GetLastError());continue;}
        EMI_VERSION ver;
        EMI_METADATA_SIZE size;
        if(!emi_read(f,IOCTL_EMI_GET_VERSION,&ver,sizeof(ver))||ver.EmiVersion!=EMI_VERSION_V2||
           !emi_read(f,IOCTL_EMI_GET_METADATA_SIZE,&size,sizeof(size))||size.MetadataSize>sizeof(buf)||
           !emi_read(f,IOCTL_EMI_GET_METADATA,buf,size.MetadataSize)){CloseHandle(f);continue;}
        EMI_METADATA_V2 *meta=(EMI_METADATA_V2 *)buf;
        if(meta->ChannelCount>32){CloseHandle(f);continue;}
        if(verbose)printf("EMI %d OEM=%ls model=%ls channels=%d\n",ver.EmiVersion,meta->HardwareOEM,meta->HardwareModel,meta->ChannelCount);
        int package=-1;
        for(int index=0;index<16;index++)m->core[index]=-1;
        EMI_CHANNEL_V2 *ch=meta->Channels;
        for(int j=0;j<meta->ChannelCount;j++){
            if((BYTE*)ch+6>buf+size.MetadataSize||ch->ChannelNameSize>sizeof(buf)||
               (BYTE*)ch+6+ch->ChannelNameSize>buf+size.MetadataSize)break;
            wchar_t name[129]={0};
            if(ch->ChannelNameSize<sizeof(name))memcpy(name,ch->ChannelName,ch->ChannelNameSize);
            if(verbose)printf(" %d [%ls] unit=%d\n",j,name,ch->MeasurementUnit);
            if(ch->MeasurementUnit==EmiMeasurementUnitPicowattHours) {
                if(wcsstr(name,L"PKG"))package=j;
                wchar_t *core=wcsstr(name,L"Core");
                if(core){int idx=_wtoi(core+4);if(idx>=0&&idx<16)m->core[idx]=j;}
            }
            ch=EMI_CHANNEL_V2_NEXT_CHANNEL(ch);
        }
        if(wanted<0?package>=0:(wanted<16&&m->core[wanted]>=0)){
            m->dev=f;m->package=package;m->channels=meta->ChannelCount;
            SetupDiDestroyDeviceInfoList(devs);
            return 1;
        }
        CloseHandle(f);
    }
    if(verbose)printf("No direct RAPL meter accessible: %lu\n",GetLastError());
    SetupDiDestroyDeviceInfoList(devs);
    return 0;
}
static int energy_sample(Meter *m,uint64_t v[32][2]){
    int len=16*m->channels;
    return emi_read(m->dev,IOCTL_EMI_GET_MEASUREMENT,v,len)==len;
}
#endif
