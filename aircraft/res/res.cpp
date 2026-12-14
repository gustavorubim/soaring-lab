#define NOMINMAX
#include "selector.h"
#include "airframe.h"
#include <cstring>
#include <XPLMPlugin.h>
#include <XPLMPlanes.h>
#include <XPLMDataAccess.h>
#include <XPLMProcessing.h>
#include <XPLMUtilities.h>
#include "audio.h"
namespace {
Mast mast;
Selector selector;
XPLMCommandRef upCmd,downCmd,sourceCmd;
XPLMDataRef knobRef,switchRef,dialRef;
Airframe air;
XPLMDataRef flexRef,waterRef,dumpRef,tempRef,limitRef,stations,gLoad,alpha,oat,ground,trim,agl;
XPLMCommandRef dumpCmd,glideCmd;
bool prepare=false;
cockpit::Sound sound;
XPLMDataRef flap,brake,wheel,tas,masterRef;
float masterOn=0;
XPLMDataRef deploy, phase, handle, motor, control, spin, clockRef, replay, paused;
XPLMDataRef stateRef, socRef, rpmRef, kwRef, battery, speed, power;
XPLMCommandRef masterCmd, mastCmd;
XPLMDataRef lcdRef;
XPLMDataRef sensors[6];
int digits[24]{};
int readDigits(void*,int* out,int start,int count) {
    if(!out)return 24;
    if(start<0 || start>=24 || count<=0)return 0;
    count=std::min(count,24-start);
    std::copy_n(digits+start,count,out);
    return count;
}
void updateLCD(){
    auto put=[](int index,int width,int value) {
        for(int i=width-1;i>=0;--i){digits[index+i]=value%10;value/=10;}
    };
    auto sensor=[](int i,float scale=1.f){
        const auto f=XPLMGetDataf(sensors[i])*scale;
        return std::isfinite(f)?int(std::lround(f)):0;
    };
    put(0,4,std::clamp(sensor(0,.3048f),0,9999));
    put(4,3,std::clamp(sensor(1,1.852f),0,999));
    put(7,3,std::clamp(sensor(2,3.6f),0,999));
    put(10,3,(sensor(3)%360+360)%360);
    int v=std::clamp(sensor(4,.0508f),-99,99);
    digits[13]=v<0?11:10;
    put(14,2,std::abs(v));
    int time=std::max(0,sensor(5));
    put(16,2,time/3600%24);
    put(18,2,time/60%60);
}
float charge{}, rpm{}, kw{};
bool active{}, owner{};
float first(XPLMDataRef ref) {
    float value{};
    XPLMGetDatavf(ref,&value,0,1);
    return value;
}
int operate(XPLMCommandRef command,XPLMCommandPhase event,void*) {
    if(event==xplm_CommandBegin && !XPLMGetDatai(replay)){
        if(command==dumpCmd && air.water>.001f)air.draining=air.draining?0.f:1.f;
        if(command==glideCmd && !XPLMGetDatai(ground) && XPLMGetDataf(agl)>75 && !mast.extend){
            XPLMSetDataf(flap,.4f);XPLMSetDataf(brake,0);XPLMSetDataf(trim,0);
            prepare=true;
        }
    }
    if(active && owner && event==xplm_CommandBegin && !XPLMGetDatai(replay)) {
        if(command==masterCmd) mast.toggleMaster();
        const auto axis=first(handle);
        if(command==mastCmd) mast.toggleMast(selector.input(axis));
        if(command==sourceCmd) selector.source(mast,axis);
        if(command==upCmd||command==downCmd) selector.turn(mast,axis,command==upCmd?1:-1);
        selector.update(mast,axis);
    }
    return 0;
}
float lastTime = -1;
float readFloat(void *v) { return *static_cast<float*>(v); }
XPLMDataRef expose(const char* name,float *v) {
    return XPLMRegisterDataAccessor(name,xplmType_Float,0,nullptr,nullptr,readFloat,nullptr,
        nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,v,nullptr);
}
void release() {
    if (owner) XPLMSetDatai(control,0);
    owner = false;
}
void identify() {
    char name[256]{}, path[512]{};
    XPLMGetNthAircraftModel(0,name,path);
    active = _stricmp(name,"JS3_RES.acf")==0;
    if (!active) release();
    mast = {};selector={};air={};prepare=false;
    sound.reset();
    masterOn=charge=rpm=kw=0;
    lastTime = -1;
}
float tick(float,float,int,void*) {
    if (lastTime < 0) identify();
    const float now = XPLMGetDataf(clockRef);
    const float dt = lastTime < 0 ? 0.f : now-lastTime;
    lastTime = now;
    updateLCD();
    if (XPLMGetDatai(replay)) { sound.reset();release();return -1.f; }
    const bool frozen=XPLMGetDatai(paused)!=0;
    if(dt<0){air={};prepare=false;}
    if(!frozen&&dt>0){
        if(prepare){
            prepare=false;
            if(!XPLMGetDatai(ground)&&XPLMGetDataf(agl)>75)XPLMSetDataf(brake,0);
        }
        air.update(dt,XPLMGetDataf(gLoad),XPLMGetDataf(tas),XPLMGetDataf(alpha),kw,
            XPLMGetDataf(oat),XPLMGetDatai(ground)!=0);
    }
    float tanks[2]{};
    if(XPLMGetDatavf(stations,tanks,1,2)==2 && air.discharge(tanks,frozen?0:dt))
        XPLMSetDatavf(stations,tanks,1,2);
    if (frozen)sound.reset();
    else if(dt>0 && flap && brake && wheel && tas)
        sound.update(int(mast.status),rpm,XPLMGetDataf(tas),XPLMGetDataf(flap),
            XPLMGetDataf(brake),XPLMGetDatai(wheel),dt,air.buffet);
    if (!active) return -1.f;
    if (!owner) {
        if (XPLMGetDatai(control)) return -1.f;
        XPLMSetDatai(control,1);
        owner = true;
        XPLMDebugString("SoaringRES: JS3 RES display and control unit active.\n");
    }
    float lever{}, angle{};
    XPLMGetDatavf(handle,&lever,0,1);
    XPLMGetDatavf(spin,&angle,0,1);
    if (dt < 0) mast = {};
    charge=std::clamp(first(battery)/74.f,0.f,100.f);
    // X-Plane can keep the virtual folding prop windmilling after the
    // visual blades are indexed. The DCU reports zero when stowed.
    rpm=mast.deployment==1 && mast.demand>.025f ? std::abs(first(speed))*9.549297f : 0.f;
    kw=std::max(0.f,first(power)*.001f);
    selector.update(mast,lever);
    lever=selector.input(lever);
    if (charge<=0) lever=0;
    lever=std::min(lever,air.limit);
    if (!XPLMGetDatai(paused)) mast.step(dt, lever, angle);
    masterOn=mast.master?1.f:0.f;
    XPLMSetDatavf(motor,&mast.demand,0,1);
    return -1.f;
}
}
PLUGIN_API int XPluginStart(char* name,char* id,char* desc) {
    strcpy_s(name,256,"SoaringRES");
    strcpy_s(id,256,"com.soaringlab.js3.res");
    strcpy_s(desc,256,"JS3 RES electric mast and throttle sequencing");
    handle=XPLMFindDataRef("sim/cockpit2/engine/actuators/throttle_ratio");
    motor=XPLMFindDataRef("sim/flightmodel/engine/ENGN_thro_use");
    control=XPLMFindDataRef("sim/operation/override/override_throttles");
    spin=XPLMFindDataRef("sim/flightmodel2/engines/prop_rotation_angle_deg");
    clockRef=XPLMFindDataRef("sim/time/total_flight_time_sec");
    replay=XPLMFindDataRef("sim/time/is_in_replay");
    paused=XPLMFindDataRef("sim/time/paused");
    battery=XPLMFindDataRef("sim/cockpit/electrical/battery_charge_watt_hr");
    speed=XPLMFindDataRef("sim/flightmodel2/engines/prop_rotation_speed_rad_sec");
    power=XPLMFindDataRef("sim/cockpit2/engine/indicators/power_watts");
    if (!battery||!speed||!power) return 0;
    const char* inputs[]={"sim/cockpit2/gauges/indicators/altitude_ft_pilot",
        "sim/cockpit2/gauges/indicators/airspeed_kts_pilot","sim/flightmodel/position/groundspeed",
        "sim/flightmodel/position/mag_psi","sim/cockpit2/gauges/indicators/total_energy_fpm",
        "sim/time/local_time_sec"};
    for(int i=0;i<6;++i)if(!(sensors[i]=XPLMFindDataRef(inputs[i])))return 0;
    lcdRef=XPLMRegisterDataAccessor("soaringlab/panel/digits",xplmType_IntArray,0,
        nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,readDigits,nullptr,nullptr,nullptr,
        nullptr,nullptr,nullptr,nullptr);
    if(!lcdRef)return 0;
    if (!handle||!motor||!control||!spin||!clockRef||!replay||!paused) return 0;
    sound.init();
    flap=XPLMFindDataRef("sim/cockpit2/controls/flap_handle_request_ratio");
    brake=XPLMFindDataRef("sim/cockpit2/controls/speedbrake_ratio");
    wheel=XPLMFindDataRef("sim/cockpit2/controls/gear_handle_down");
    tas=XPLMFindDataRef("sim/flightmodel/position/true_airspeed");
    stations=XPLMFindDataRef("sim/flightmodel/weight/m_stations");
    gLoad=XPLMFindDataRef("sim/flightmodel/forces/g_nrml");
    alpha=XPLMFindDataRef("sim/flightmodel/position/alpha");
    oat=XPLMFindDataRef("sim/weather/aircraft/temperature_ambient_deg_c");
    ground=XPLMFindDataRef("sim/flightmodel/failures/onground_any");
    agl=XPLMFindDataRef("sim/flightmodel/position/y_agl");
    trim=XPLMFindDataRef("sim/cockpit2/controls/elevator_trim");
    if(!stations||!gLoad||!alpha||!oat||!ground||!trim||!agl||!tas||!brake||!flap)return 0;
    flexRef=expose("soaringlab/wing/flex",&air.flex);
    dumpRef=expose("soaringlab/water/draining",&air.draining);
    waterRef=expose("soaringlab/water/kg",&air.water);
    tempRef=expose("soaringlab/res/temperature_c",&air.temperature);
    limitRef=expose("soaringlab/res/power_limit",&air.limit);
    dumpCmd=XPLMCreateCommand("soaringlab/water/toggle","JS3 open or close both water valves");
    glideCmd=XPLMCreateCommand("soaringlab/glide/prepare","JS3 neutral flaps, trim and closed airbrakes");
    masterRef=expose("soaringlab/res/master_on",&masterOn);
    deploy=expose("soaringlab/res/deployment",&mast.deployment);
    phase=expose("soaringlab/res/angle",&mast.angle);
    stateRef=expose("soaringlab/res/status",&mast.status);
    socRef=expose("soaringlab/res/battery_percent",&charge);
    rpmRef=expose("soaringlab/res/rpm",&rpm);
    kwRef=expose("soaringlab/res/kw",&kw);
    knobRef=expose("soaringlab/res/power_setting",&selector.position);
    switchRef=expose("soaringlab/res/mast_switch",&selector.switchUp);
    dialRef=expose("soaringlab/res/dial_mode",&selector.dial);
    upCmd=XPLMCreateCommand("soaringlab/res/power_up","JS3 RES turn power dial clockwise");
    downCmd=XPLMCreateCommand("soaringlab/res/power_down","JS3 RES turn power dial counterclockwise");
    sourceCmd=XPLMCreateCommand("soaringlab/res/source","JS3 RES select dial or throttle axis at idle");
    if(!knobRef||!switchRef||!dialRef||!upCmd||!downCmd||!sourceCmd)return 0;
    masterCmd=XPLMCreateCommand("soaringlab/res/master","JS3 RES master power");
    mastCmd=XPLMCreateCommand("soaringlab/res/pylon","JS3 RES extend or retract pylon");
    return masterRef && deploy && phase && stateRef && socRef && rpmRef && kwRef && masterCmd && mastCmd;
}
PLUGIN_API int XPluginEnable() {
    lastTime=-1;
    for(auto c:{dumpCmd,glideCmd,upCmd,downCmd,sourceCmd})XPLMRegisterCommandHandler(c,operate,1,nullptr);
    XPLMRegisterCommandHandler(masterCmd,operate,1,nullptr);
    XPLMRegisterCommandHandler(mastCmd,operate,1,nullptr);
    XPLMRegisterFlightLoopCallback(tick,-1,nullptr);
    return 1;
}
PLUGIN_API void XPluginReceiveMessage(XPLMPluginID sender,int msg,void* param) {
    if (sender==XPLM_PLUGIN_XPLANE && msg==XPLM_MSG_PLANE_LOADED && !param) identify();
}
PLUGIN_API void XPluginDisable() {
    sound.reset();
    for(auto c:{dumpCmd,glideCmd,upCmd,downCmd,sourceCmd})XPLMUnregisterCommandHandler(c,operate,1,nullptr);
    XPLMUnregisterCommandHandler(masterCmd,operate,1,nullptr);
    XPLMUnregisterCommandHandler(mastCmd,operate,1,nullptr);
    XPLMUnregisterFlightLoopCallback(tick,nullptr);
    release();
}
PLUGIN_API void XPluginStop() {
    sound.reset();
    XPLMUnregisterDataAccessor(masterRef);
    XPLMUnregisterDataAccessor(lcdRef);
    for(auto d:{knobRef,switchRef,dialRef,stateRef,socRef,rpmRef,kwRef,flexRef,dumpRef,waterRef,tempRef,limitRef}) XPLMUnregisterDataAccessor(d);
    XPLMUnregisterDataAccessor(deploy);
    XPLMUnregisterDataAccessor(phase);
}
