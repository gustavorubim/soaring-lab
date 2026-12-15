// Headless host for the real callbacks, using the SDK's actual C signatures.
#include <XPLMDefs.h>
#undef XPLM_API
#define XPLM_API
#include "plugin.cpp"
#include <cassert>
#include <cstdio>
#include <map>

static std::map<std::string,float> values;
static int instances=0,objects=0,writes=0;
static bool installed=false;
static const char* path="C:/Sim/Aircraft/Lab/JS3.acf";
static bool globalInstall=false,ownerPresent=false;
static std::map<std::string,Ref> registered;
static Point converted{};
static int conversions=0;
static double mappedLat=45.7398123456789, mappedLon=7.3688987654321;
static int beeps=0,bindings=0;
static auto& audio=values["sim/cockpit2/switches/total_energy_audio_on"];

extern "C" {
XPLMCommandRef XPLMFindCommand(const char* name){
    assert(!strcmp(name,"sim/systems/total_energy_audio_toggle"));return &audio;
}
void XPLMCommandOnce(XPLMCommandRef c){assert(c==&audio);audio=1-audio;++beeps;}
XPLMCommandRef XPLMCreateCommand(const char* name,const char*){
    assert(!strcmp(name,"soaringlab/lift/toggle"));return &bindings;
}
void XPLMRegisterCommandHandler(XPLMCommandRef c,XPLMCommandCallback_f f,int,void*){
    assert(c==&bindings && f==togglePractice);++bindings;
}
void XPLMUnregisterCommandHandler(XPLMCommandRef c,XPLMCommandCallback_f f,int,void*){
    assert(c==&bindings && f==togglePractice);--bindings;
}
XPLMProbeRef XPLMCreateProbe(XPLMProbeType){return &objects;}
void XPLMDestroyProbe(XPLMProbeRef){}
XPLMProbeResult XPLMProbeTerrainXYZ(XPLMProbeRef,float,float,float,XPLMProbeInfo_t*){return xplm_ProbeMissed;}
void XPLMLocalToWorld(double x,double y,double z,double* lat,double* lon,double* altitude) {
    converted={x,y,z}; ++conversions;
    *lat=mappedLat; *lon=mappedLon; *altitude=750+y;
    if(placed && version) {
        *lat-=(z-center.z)/north;
        *lon+=(x-center.x)/east;
    }
}
void XPLMWorldToLocal(double lat,double lon,double altitude,double* x,double* y,double* z) {
    *x=center.x+(lon-mappedLon)*east; *z=center.z-(lat-mappedLat)*north; *y=altitude-750;
}
void XPLMGetSystemPath(char* p) { strcpy_s(p,512,"C:\\Sim\\"); }
XPLMPluginID XPLMGetMyID() {return 32;}
XPLMPluginID XPLMFindPluginBySignature(const char*){return ownerPresent?31:XPLM_NO_PLUGIN_ID;}
void XPLMGetPluginInfo(XPLMPluginID,char*,char* p,char*,char*) {
    strcpy_s(p,512,globalInstall?"C:/Sim/Resources/plugins/SoaringWeather/win_x64/SoaringWeather.xpl":
        "C:/Sim/Aircraft/Lab/plugins/SoaringLift/win_x64/SoaringLift.xpl");
}
void XPLMGetNthAircraftModel(int,char* f,char* p) {
    strcpy_s(f,256,strrchr(path,'/')+1);
    strcpy_s(p,512,path);
}
XPLMObjectRef XPLMLoadObject(const char* p) {
    assert(std::string(p).starts_with(globalInstall?"Resources/plugins/SoaringWeather/markers/":"Aircraft/Lab/plugins/SoaringLift/markers/"));
    ++objects;
    return &objects;
}
void XPLMUnloadObject(XPLMObjectRef) {--objects;}
void XPLMDebugString(const char*) {}
XPLMInstanceRef XPLMCreateInstance(XPLMObjectRef,const char** refs) {
    assert(!*refs); ++instances; return &instances;
}
void XPLMDestroyInstance(XPLMInstanceRef) {--instances;}
void XPLMInstanceSetPosition(XPLMInstanceRef,const XPLMDrawInfo_t* p,const float*) {
    assert(std::isfinite(p->x) && std::isfinite(p->y) && std::isfinite(p->z));
}
void XPLMEnableFeature(const char*,int) {}
XPLMDataRef XPLMFindDataRef(const char* n) { return &values[n]; }
int XPLMGetDatai(Ref d) {return int(*static_cast<float*>(d));}
float XPLMGetDataf(Ref d) {return *static_cast<float*>(d);}
double XPLMGetDatad(Ref d) {return XPLMGetDataf(d);}
int XPLMGetDatavf(Ref d,float* out,int,int) {*out=XPLMGetDataf(d);return 1;}
void XPLMSetDataf(Ref d,float f) {assert(d==data.force||d==data.roll);++writes;*static_cast<float*>(d)=f;}
int XPLMCanWriteDataRef(Ref) {return 1;}
Ref XPLMRegisterDataAccessor(const char* name,XPLMDataTypeID type,int writable,
    XPLMGetDatai_f getInt,XPLMSetDatai_f setInt,
    XPLMGetDataf_f,XPLMSetDataf_f,XPLMGetDatad_f getDbl,XPLMSetDatad_f setDbl,
    XPLMGetDatavi_f,XPLMSetDatavi_f,XPLMGetDatavf_f,XPLMSetDatavf_f,
    XPLMGetDatab_f,XPLMSetDatab_f,void* flag,void* writer) {
    assert(registered.emplace(name,flag).second);
    if (writable) {
        assert(type==xplmType_Int && flag==writer && ((getInt==readSwitch && setInt==writeSwitch)||(getInt==readSetting&&setInt==writeSetting)));
    } else {
        assert(!setInt && !setDbl && !writer);
        if (type==xplmType_Int) assert((getInt==readSwitch && flag==&placed) ||
            (getInt==readIndication && flag==&indication));
        else assert((type==xplmType_Double && getDbl==readDegrees)||(type==xplmType_FloatArray && flag==surface.data()));
    }
    return flag;
}
void XPLMUnregisterDataAccessor(Ref ref) {
    assert(std::erase_if(registered,[ref](const auto& record){return record.second==ref;})==1);
}
void XPLMRegisterFlightLoopCallback(XPLMFlightLoop_f,float,void*) {installed=true;}
void XPLMUnregisterFlightLoopCallback(XPLMFlightLoop_f,void*) {installed=false;}
}

int main(){
    auto set=[](Ref d,float value){*static_cast<float*>(d)=value;};
    auto step=[] {tick(0,0,0,nullptr);};
    char a[256],b[256],c[256];
    assert(XPluginStart(a,b,c) && XPluginEnable() && installed && objects==4);
    assert(registered.size()==42 && bindings==1);
    step();assert(!audio && !beeps);
    values["sim/cockpit2/switches/avionics_power_on"]=1;
    step();assert(audio==1 && beeps==1);
    audio=0;step();assert(!audio && beeps==1);
    assert(sky::exposure(.6,.8,0,false,90,35,false)>sky::exposure(-.6,.8,0,false,90,35,false));
    assert(sky::exposure(0,1,0,true,0,50,false)<.05);
    assert(sky::exposure(0,1,0,false,0,25,true)<.3);
    auto coastal=day;coastal.front=85;
    assert(sky::convergence(coastal,0,0,0,1500)>1);
    assert(sky::convergence(coastal,12000,0,0,1500)<.01);
    assert(!sky::rotor(1,1800,2,15)&&sky::rotor(1,300,1,18)!=0);
    set(sun,55);
    assert(sky::heating(-2)==0 && sky::heating(25)<1);
    auto ridge=[](double d){return 2000.-std::min(1400.,std::abs(4000-d)*.65);};
    assert(sky::leeWave(17,6.5,2400,ridge)>1);
    assert(sky::leeWave(8,6.5,2400,ridge)==0);
    assert(sky::leeWave(17,9,2400,ridge)==0);
    assert(sky::leeWave(17,6.5,2400,[](double){return NAN;})==0);
    const auto check=sky::evolve(day,{0,0},50,1700);
    assert(std::abs(check.peak-2.380645)<.00001 && std::abs(check.width-153.1939)<.0001);
    assert(registered.at("soaringlab/lift/placed")==placedRef);
    assert(registered.at("soaringlab/lift/latitude")==latRef);
    assert(registered.at("soaringlab/lift/longitude")==lonRef);
    auto unavailable=[] {
        assert(!readSwitch(placedRef) && !readDegrees(latRef) && !readDegrees(lonRef));
    };
    step();
    unavailable();
    assert(!visible && !active && instances==0);
    writeSwitch(activeRef,1);
    assert(!active);
    writeSwitch(showRef,1);
    unavailable();
    step();
    assert(instances==1 && center.z==-800 && !active);
    assert(readSwitch(placedRef) && readDegrees(latRef)==mappedLat && readDegrees(lonRef)==mappedLon);
    assert(separation(converted,center)==0);
    set(data.kg,400); set(data.airspeed,30); set(data.altitude,250);
    for(int i=1;i<=135;i++) {
        // Start at the origin, pass the cell and return to its centre.
        set(data.seconds,float(i)); set(data.pz,i<=81 ? -30.f*i : -800.f-(135-i)*30.f);
        step();
        if(i<=6) assert(instances==1);
    }
    assert(writes==0 && instances==121);
    assert(conversions==1 && readDegrees(latRef)==mappedLat && readDegrees(lonRef)==mappedLon);
    assert(indication==Markers && updraft==0);
    togglePractice(toggleCmd,xplm_CommandBegin,nullptr);
    togglePractice(toggleCmd,xplm_CommandEnd,nullptr);
    set(data.force,50);
    step();
    assert(active && indication==Rising && std::abs(updraft-2)<.001);
    assert(writes==1 && std::abs(XPLMGetDataf(data.force)-(50-400*9.80665*2/30))<.001);
    set(data.paused,1); step(); assert(writes==1);
    set(data.paused,0);set(data.ground,1);step(); assert(!active && writes==1);
    assert(indication==Ground && !updraft);
    set(data.ground,0);set(data.replay,1);step();assert(!visible && instances==0);
    unavailable();
    set(data.replay,0);path="Aircraft/Lab/JS3_RES.acf";
    writeSwitch(showRef,1);writeSwitch(activeRef,1);set(data.power,1200);step();
    assert(visible && !active && instances==1);
    assert(indication==Motor && !updraft);
    set(data.power,0);step();assert(indication==Markers && !active && writes==1);
    set(data.airspeed,16);step();assert(indication==Speed);
    set(data.airspeed,30);
    writeSwitch(activeRef,1);path="C:/Sim/Aircraft/Other/JS3.acf";step();
    assert(!visible && !active && !instances && writes==1);
    path="Aircraft/Lab/JS3.acf"; writeSwitch(showRef,1);step();
    XPluginReceiveMessage(XPLM_PLUGIN_XPLANE,XPLM_MSG_PLANE_UNLOADED,nullptr);
    assert(!instances && !visible && !active);
    unavailable();
    mappedLat=0; mappedLon=-135.753122999999;
    writeSwitch(showRef,1);step();
    assert(readSwitch(placedRef) && readDegrees(latRef)==0 && readDegrees(lonRef)==mappedLon);
    writeSwitch(showRef,0);unavailable();
    mappedLat=-27.6543216789; mappedLon=0;
    writeSwitch(showRef,1);step();
    assert(instances==1 && readSwitch(placedRef) && readDegrees(latRef)==mappedLat && !readDegrees(lonRef));
    writeSwitch(showRef,0);step();unavailable();
    mappedLat=NAN;
    writeSwitch(showRef,1);step();unavailable();
    assert(!instances && !visible);
    mappedLat=20;
    writeSwitch(fieldRef,1);
    writeSwitch(showRef,1);step();
    assert(count>5 && count<40 && instances==7+int(count) && field && !active);
    assert(readDegrees(regionRef)==1 && readDegrees(topRef)==2300);
    region::Offset point{};
    assert(region::generate(-1,-1,anchors,point)&&point.east==-2735&&point.north==-2128);
    assert(region::generate(0,-1,anchors,point)&&point.east==-30&&point.north==-2251);
    assert(!region::generate(0,0,anchors,point));
    assert(readDegrees(columns[0].latRef)==mappedLat);
    writeSwitch(activeRef,1);
    const auto start=previous;
    const auto end=columns[0].location;
    for(int i=1;i<=20;i++){
        set(data.px,float(start.x+(end.x-start.x)*i/20));
        set(data.pz,float(start.z+(end.z-start.z)*i/20));
        set(data.force,0);step();
    }
    assert(active && std::abs(XPLMGetDataf(data.force)+400*9.80665*2/30)<.001);
    // Leave the exercise circuit and descend 400 m to a regional core.
    const auto away=Point{center.x-2735,center.y-400,center.z+2128};
    for(int i=1;i<=32;i++){
        set(data.px,float(end.x+(away.x-end.x)*i/32));
        set(data.py,float(end.y+(away.y-end.y)*i/32));
        set(data.pz,float(end.z+(away.z-end.z)*i/32));
        set(data.force,0);step();
    }
    assert(active && std::abs(XPLMGetDataf(data.force)+400*9.80665*2/30)<.001);
    writeSwitch(activeRef,0);
    writeSetting(&settings[6],0);
    writeSetting(&settings[3],900);
    writeSetting(&settings[4],0);
    writeSetting(&settings[0],1);
    writeSetting(&settings[8],2);
    writeSwitch(activeRef,1);
    set(data.force,0);step();
    assert(!instances && active && placed && version==1);
    // Fly back to the first anchor and cross its steep sides.
    for(int i=1;i<=32;i++){
        set(data.px,float(away.x+(center.x-away.x)*i/32));
        set(data.pz,float(away.z+(center.z-away.z)*i/32));step();
    }
    set(data.px,float(center.x+100));step();
    assert(torque>0 && updraft>0);
    set(data.px,float(center.x-100));step();
    assert(torque<0 && updraft>0);
    set(data.px,float(center.x-255));step();assert(updraft<0);
    float packet[300]{};
    assert(readSurface(nullptr,nullptr,0,0)>=21 && readSurface(nullptr,packet,0,300)<=264 && packet[2]==1);
    const auto sink=updraft;
    writeSetting(&settings[8],0);step();
    assert(instances && updraft==sink);
    writeSetting(&settings[1],49);assert(day.peak==26);
    writeSetting(&settings[8],1);set(data.seconds,lastTime+100);step();
    assert(!instances && active);
    writeSwitch(activeRef,0);
    writeSetting(&settings[8],0);
    writeSetting(&settings[0],0);
    writeSwitch(activeRef,1);
    set(data.force,0);set(data.altitude,75);step();assert(!active && XPLMGetDataf(data.force)==0);
    assert(indication==Low && !updraft);
    writeSwitch(showRef,0);step();assert(!field && !instances && !active && !count && !readDegrees(regionRef));
    assert(readIndication(nullptr)==Off);
    set(data.altitude,250);
    togglePractice(toggleCmd,xplm_CommandBegin,nullptr);step();
    assert(visible && field && active && readIndication(nullptr)==Neutral);
    togglePractice(toggleCmd,xplm_CommandBegin,nullptr);step();
    assert(!active && readIndication(nullptr)==Markers);
    writeSwitch(showRef,0);step();
    writeSwitch(showRef,1);step();
    XPluginDisable();
    unavailable();
    assert(!installed && !objects && !instances && !bindings);
    audio=1;
    writeSwitch(showRef,1); assert(!visible);
    assert(XPluginEnable());writeSwitch(showRef,1);step();assert(instances==1);
    XPluginStop();
    assert(!installed && !objects && !instances && registered.empty() && !bindings && audio==1 && beeps==1);
    ownerPresent=true;
    assert(XPluginStart(a,b,c) && XPluginEnable() && delegated && registered.empty() && !installed);
    XPluginStop();
    globalInstall=true;
    assert(XPluginStart(a,b,c) && XPluginEnable() && globalScope && !delegated && bindings==1);
    path="Aircraft/Laminar Research/Schleicher ASK 21/ASK21.acf";
    set(glider,1);set(engines,0);set(data.power,9999);
    togglePractice(toggleCmd,xplm_CommandBegin,nullptr);step();
    assert(active && placed && field && pureGlider);
    dynamicSky=1;
    XPluginReceiveMessage(XPLM_PLUGIN_XPLANE,XPLM_MSG_PLANE_UNLOADED,nullptr);
    assert(!visible && !active && !instances && !dynamicSky);
    set(glider,0);writeSwitch(showRef,1);step();assert(!visible && !active);
    set(glider,1);set(engines,1);
    togglePractice(toggleCmd,xplm_CommandBegin,nullptr);step();
    assert(visible && !active && indication==Motor);
    XPluginStop();
    assert(!installed && !objects && !instances && registered.empty() && !bindings);
    puts("Lifecycle, paths, read-only placement, coordinates, force, aircraft isolation and cleanup passed");
}
