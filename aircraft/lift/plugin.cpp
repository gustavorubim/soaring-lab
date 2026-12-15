// One build, two installation scopes. A simulator-wide instance owns the
// field when installed. The JS3 copy remains usable on a standalone install.
#include "cell.h"
#include "region.h"
#include "atmosphere.h"
#include <XPLMDataAccess.h>
#include <XPLMGraphics.h>
#include <XPLMInstance.h>
#include <XPLMPlanes.h>
#include <XPLMPlugin.h>
#include <XPLMProcessing.h>
#include <XPLMScenery.h>
#include <XPLMUtilities.h>
#include <array>
#include <cstring>
#include <string>

namespace {
using Ref = XPLMDataRef;
constexpr auto globalId="com.soaringlab.weather";
bool globalScope=false,delegated=false;
Ref glider=nullptr,engines=nullptr;
int engineCount=0;
struct Inputs {
    Ref px, py, pz, track, heading, groundSpeed, airspeed, kg, altitude, ground;
    Ref replay, paused, seconds, te, force, power, roll, bank;
    bool init() {
        bool ok = true;
        auto find = [&](const char* n){
            auto d=XPLMFindDataRef(n);
            if (!d) ok=false;
            return d;
        };
        px=find("sim/flightmodel/position/local_x");
        py=find("sim/flightmodel/position/local_y");
        pz=find("sim/flightmodel/position/local_z");
        track=find("sim/flightmodel/position/hpath");
        heading=find("sim/flightmodel/position/psi");
        groundSpeed=find("sim/flightmodel/position/groundspeed");
        airspeed=find("sim/flightmodel/position/true_airspeed");
        kg=find("sim/flightmodel/weight/m_total");
        altitude=find("sim/flightmodel/position/y_agl");
        ground=find("sim/flightmodel/failures/onground_any");
        replay=find("sim/time/is_in_replay");
        paused=find("sim/time/paused");
        seconds=find("sim/time/total_flight_time_sec");
        te=find("sim/cockpit2/gauges/indicators/total_energy_fpm");
        force=XPLMFindDataRef("sim/flightmodel/forces/faxil_plug_acf");
        roll=XPLMFindDataRef("sim/flightmodel/forces/L_plug_acf");
        bank=find("sim/flightmodel/position/phi");
        power=XPLMFindDataRef("sim/flightmodel/engine/ENGN_power");
        return ok;
    }
} data;

Ref showRef=nullptr, activeRef=nullptr;
Ref placedRef=nullptr, latRef=nullptr, lonRef=nullptr;
bool enabled=false, visible=false, active=false;
// The supplementary instrument displays these codes (res/display.py).
enum Indication { Off, Markers, Ground, Motor, Low, Speed, Unavailable, Neutral, Rising, Sink, Ceiling };
Indication indication=Off;
int readIndication(void*){return visible ? indication : Off;}
Ref indicationRef=nullptr;
XPLMCommandRef toggleCmd=nullptr;
bool audioPending=true;
void indicate(Indication value) {
    if(indication==value)return;
    if(value<=Unavailable || value==Ceiling || indication<=Unavailable || indication==Ceiling){
        static constexpr const char* names[]={"off","markers only","on ground","motor power","low AGL",
            "airspeed outside range","data unavailable","active","updraft","sink","above thermal ceiling"};
        XPLMDebugString((std::string("SoaringLift: ")+names[value]+"\n").c_str());
    }
    indication=value;
}
bool placed=false;
double latitude=0, longitude=0;
constexpr std::array<const char*,4> names{"climb","sink","level","practice"};
std::array<XPLMObjectRef,4> symbols{};
struct Marker {
    XPLMInstanceRef obj{};
    int kind=-1;
    void clear() {
        if (obj) XPLMDestroyInstance(obj);
        obj=nullptr;
        kind=-1;
    }
    bool place(int type,Point p) {
        if (kind!=type) {
            clear();
            const char* noRefs[] = {nullptr};
            obj=XPLMCreateInstance(symbols[type],noRefs);
            if (!obj) return false;
            kind=type;
        }
        XPLMDrawInfo_t at{};
        at.structSize=sizeof(at);
        at.x=float(p.x); at.y=float(p.y); at.z=float(p.z);
        const float blank=0;
        XPLMInstanceSetPosition(obj,&at,&blank);
        return true;
    }
};

std::array<Marker,120> trail;
// Buffer the latest samples so the chase camera never starts inside a diamond.
struct Sample { Point point{}; int kind=-1; };
std::array<Sample,6> pending;
size_t nextSample=0;
size_t cursor=0;
Marker rings;
// Six outlying columns in a circuit relative to the entry track. All geometry
// and energy contributions use the same positions, published in world degrees.
struct Column {
    int forward, right;
    Point location{};
    Marker symbol{};
    double lat=0, lon=0;
    Ref latRef=nullptr, lonRef=nullptr;
};
std::array<Column,6> columns{{{3200,950},{6200,150},{7400,-2850},
                             {4950,-5200},{1850,-4100},{-850,-2150}}};
bool field=false;
Ref fieldRef=nullptr, regionRef=nullptr, topRef=nullptr;
double version=0, ceiling=0;
constexpr double north=111195.;
double east=0;
std::array<region::Offset,7> anchors{};
struct Nearby { region::Offset source{}; Point location{}; Marker symbol{}; };
std::array<Nearby,81> local{};
size_t count=0;
Point lastRefresh{};
bool refreshed=false;
Point center{}, previous{};
float lastSample=0,lastTime=0;
std::string directory;
std::string simulator;
bool pureGlider=false;
sky::Day day;
int dynamicSky=0,hints=0;
double elapsed=0,updraft=0,torque=0,epoch=0;
struct Setting {
    const char* name;
    int *value,low,high;
    Ref ref{};
};
Setting settings[]={
    {"dynamic",&dynamicSky,0,1},{"peak",&day.peak,5,50},{"base",&day.base,600,5500},
    {"period",&day.period,360,1800},{"gust",&day.gust,0,100},{"seed",&day.seed,1,9999},
    {"wind",&day.wind,0,40},{"from",&day.from,0,359},{"hints",&hints,0,2},{"wave",&day.wave,0,1},
    {"terrain",&day.terrain,0,100},{"front",&day.front,0,100},{"cover",&day.cover,0,75}
};
Ref elapsedRef{},updraftRef{},torqueRef{};
int readSetting(void* ctx){return *static_cast<Setting*>(ctx)->value;}
void writeSetting(void* ctx,int value){
    auto& s=*static_cast<Setting*>(ctx);
    if(!enabled||value<s.low||value>s.high)return;
    if(s.value!=&hints && active)return;
    if(s.value==&dynamicSky && value && !dynamicSky)epoch=lastTime;
    *s.value=value;
    refreshed=false;
}
bool showHints(){return hints==0 || (hints==1 && elapsed<90);}
bool initialized=false;
XPLMProbeRef probe{};
Ref zLevels{},temps{},windNow{},windFrom{},sun{},heatRef{},waveRef{};
double heat=1,wave=0,targetWave=0,nextProbe=0,rotor=0,front=0;
Ref sunBearing{},surfaceRef{},rotorRef{},frontRef{};
// Per-source terrain factors in anchor-relative metres. The planner consumes
// this compact cache, keeping hover, marker and force strengths consistent.
std::array<float,88*3> surface{};
int surfaces=0;
int readSurface(void*,float* out,int offset,int length){
    const int n=3*surfaces;
    if(!out)return n;
    if(offset<0||offset>=n||length<=0)return 0;
    const int size=std::min(n-offset,length);
    std::copy_n(surface.data()+offset,size,out);return size;
}
double siteGain(Point p){
    if(!probe||!day.terrain||!sunBearing||!sun)return 1.;
    XPLMProbeInfo_t site{};site.structSize=sizeof(site);
    if(XPLMProbeTerrainXYZ(probe,float(p.x),10000.f,float(p.z),&site)!=xplm_ProbeHitTerrain)return 1.;
    const double angle=XPLMGetDataf(sunBearing),elevation=XPLMGetDataf(sun);
    if(!std::isfinite(angle+elevation+site.locationY+site.normalY+site.normalX+site.normalZ))return 1.;
    bool shadow=false;
    if(elevation>0&&elevation<50&&!site.is_wet){
        for(double d:{450.,1350.,3000.}){
            XPLMProbeInfo_t obstacle{};obstacle.structSize=sizeof(obstacle);
            if(XPLMProbeTerrainXYZ(probe,float(p.x+d*std::sin(angle*sky::rad)),10000.f,
                float(p.z-d*std::cos(angle*sky::rad)),&obstacle)==xplm_ProbeHitTerrain &&
                obstacle.locationY>site.locationY+d*std::tan(elevation*sky::rad)){shadow=true;break;}
        }
    }
    double gain=sky::exposure(site.normalX,site.normalY,site.normalZ,site.is_wet!=0,angle,elevation,shadow);
    double lat,lon,height;
    XPLMLocalToWorld(site.locationX,site.locationY,site.locationZ,&lat,&lon,&height);
    if(std::isfinite(height))gain*=sky::smooth((day.base-height)/400.);
    return 1.+(gain-1.)*day.terrain*.01;
}
void localWeather(Point pos,double now,double dt){
    heat=sun?sky::heating(XPLMGetDataf(sun)):1.;
    if(!probe||!temps||!zLevels||!windNow||!windFrom||!day.wave){
        targetWave=wave=0;return;
    }
    if(now>=nextProbe){
        nextProbe=now+.8;
        targetWave=0;
        double lat,lon,msl;
        XPLMLocalToWorld(pos.x,pos.y,pos.z,&lat,&lon,&msl);
        float z[13]{},temp[13]{};
        const double speed=XPLMGetDataf(windNow);
        const double bearing=sky::rad*XPLMGetDataf(windFrom);
        if(speed>=10 && std::isfinite(bearing) && XPLMGetDatavf(temps,temp,0,13)==13 &&
            XPLMGetDatavf(zLevels,z,0,13)==13){
            for(int i=1;i<13;i++){
                if(!(msl>=z[i-1]&&msl<=z[i]&&z[i]-z[i-1]>100))continue;
                const double lapse=1000.*(temp[i-1]-temp[i])/(z[i]-z[i-1]);
                targetWave=sky::leeWave(speed,lapse,pos.y,[&](double distance)->double{
                    XPLMProbeInfo_t hit{};hit.structSize=sizeof(hit);
                    auto result=XPLMProbeTerrainXYZ(probe,float(pos.x+distance*std::sin(bearing)),
                        10000.f,float(pos.z-distance*std::cos(bearing)),&hit);
                    return result==xplm_ProbeHitTerrain?hit.locationY:NAN;
                });
                break;
            }
        }
    }
    wave+=(targetWave-wave)*(1.-std::exp(-std::clamp(dt,0.,.25)/2.));
}

// Both XPLMGetPluginInfo and XPLMGetNthAircraftModel can supply absolute paths.
// XPLMLoadObject requires an X-System-relative path.
const char* relativePath(char* p) {
    for (char* sep=p; *sep; ++sep) if (*sep=='\\') *sep='/';
    if (!simulator.empty() && !_strnicmp(p,simulator.c_str(),simulator.size()))
        return p+simulator.size();
    return p[0]=='.' && p[1]=='/' ? p+2 : p;
}

bool ownAircraft() {
    if(globalScope){
        if(!glider || !engines || XPLMGetDatai(glider)!=1)return false;
        engineCount=XPLMGetDatai(engines);
        pureGlider=engineCount==0;
        return engineCount>=0 && engineCount<=16;
    }
    char file[512]{}, path[2048]{};
    XPLMGetNthAircraftModel(0,file,path);
    pureGlider=!_stricmp(file,"JS3.acf");
    engineCount=pureGlider?0:1;
    if (!pureGlider && _stricmp(file,"JS3_RES.acf")) return false;
    auto name=relativePath(path);
    auto end=std::strrchr(path,'/');
    if (!end) return false;
    end[1]=0;
    return _stricmp(name,directory.c_str())==0;
}

void clear() {
    indicate(Off);
    field=false;
    version=ceiling=0;
    initialized=false;
    wave=targetWave=nextProbe=front=rotor=0;heat=1;surfaces=0;
    elapsed=epoch=updraft=torque=0;
    refreshed=false;
    for(auto& item:local)item.symbol.clear();
    count=0;
    for(auto& c:columns)c.symbol.clear();
    active=false;
    visible=false;
    placed=false;
    latitude=longitude=0;
    rings.clear();
    for(auto& m:trail) m.clear();
    pending.fill(Sample{});
    nextSample=0;
    cursor=0;
    lastSample=lastTime=0;
}
void unload() {
    clear();
    for(auto& asset:symbols) {
        if (asset) XPLMUnloadObject(asset);
        asset=nullptr;
    }
}
bool load() {
    char path[2048]{};
    XPLMGetSystemPath(path);
    simulator.clear();
    simulator=relativePath(path);
    if (simulator.empty()) return false;
    if (simulator.back()!='/') simulator+='/';
    XPLMGetPluginInfo(XPLMGetMyID(),nullptr,path,nullptr,nullptr);
    std::string folder(relativePath(path));
    const auto sep=folder.find_last_of("/\\");
    if (sep==std::string::npos) return false;
    folder.resize(sep);
    const auto root=folder.find_last_of("/\\");
    if (root==std::string::npos) return false;
    folder.resize(root+1);
    if(!globalScope){
    auto aircraft=folder.find_last_of("/\\",folder.size()-2);
    if (aircraft==std::string::npos || aircraft<2) return false;
    aircraft=folder.find_last_of("/\\",aircraft-1);
    if (aircraft==std::string::npos) return false;
    directory=folder.substr(0,aircraft+1);
    }
    for(size_t i=0;i<symbols.size();i++) {
        auto pathObj=folder+"markers/"+names[i]+".obj";
        symbols[i]=XPLMLoadObject(pathObj.c_str());
        if (!symbols[i]) {
            XPLMDebugString("SoaringLift: marker asset unavailable. Disabled.\n");
            return false;
        }
    }
    return true;
}

int readSwitch(void* context) { return *static_cast<bool*>(context); }
void writeSwitch(void* context,int value) {
    if (!enabled || (value && globalScope && !ownAircraft())) return;
    if (context==&field) {
        if (!visible) field=value==1;
    } else if (context==&visible) {
        visible=value==1;
        if (!visible) {
            // Remove the point from the map immediately. Scene objects are
            // released by the main flight callback, never from a dataref setter.
            field=active=placed=false;
            latitude=longitude=0;
        }
    } else {
        active=visible && value==1;
    }
}
int togglePractice(XPLMCommandRef,XPLMCommandPhase phase,void*) {
    if(phase==xplm_CommandBegin && enabled && ownAircraft() && !XPLMGetDatai(data.replay)){
        if(!visible){
            writeSwitch(&field,1);
            writeSwitch(&visible,1);
        }
        writeSwitch(&active,!active);
    }
    return 0;
}
Ref registerSwitch(const char* name,bool& state) {
    return XPLMRegisterDataAccessor(name,xplmType_Int,1,readSwitch,writeSwitch,
        nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,
        &state,&state);
}
double readDegrees(void* context) {
    return placed ? *static_cast<double*>(context) : 0.0;
}
Ref registerDegrees(const char* name,double& degrees) {
    return XPLMRegisterDataAccessor(name,xplmType_Double,0,
        nullptr,nullptr,nullptr,nullptr,readDegrees,nullptr,
        nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,&degrees,nullptr);
}
void unregisterRefs() {
    if(indicationRef)XPLMUnregisterDataAccessor(indicationRef);
    indicationRef=nullptr;
    for(auto& s:settings)if(s.ref){XPLMUnregisterDataAccessor(s.ref);s.ref=nullptr;}
    for(auto r:{elapsedRef,updraftRef,torqueRef,heatRef,waveRef,rotorRef,frontRef,surfaceRef})if(r)XPLMUnregisterDataAccessor(r);
    elapsedRef=updraftRef=torqueRef=heatRef=waveRef=rotorRef=frontRef=surfaceRef=nullptr;
    for(auto& c:columns) {
        if(c.latRef)XPLMUnregisterDataAccessor(c.latRef);
        if(c.lonRef)XPLMUnregisterDataAccessor(c.lonRef);
        c.latRef=c.lonRef=nullptr;
    }
    if(fieldRef)XPLMUnregisterDataAccessor(fieldRef);
    fieldRef=nullptr;
    for (auto ref : {showRef,activeRef,placedRef,latRef,lonRef,regionRef,topRef})
        if (ref) XPLMUnregisterDataAccessor(ref);
    showRef=activeRef=placedRef=latRef=lonRef=regionRef=topRef=nullptr;
}

// Keep only nearby markers instantiated. Reuse the same bounded pool as the
// aircraft moves. Reproject from the geographic catalogue at flight altitude.
bool refresh(Point pos) {
    static double drawnAt=-1;
    static bool shown=false;
    if(refreshed && separation(pos,lastRefresh)<200 && shown==showHints() &&
        (!dynamicSky || (elapsed>=drawnAt && elapsed-drawnAt<.45)))return true;
    drawnAt=elapsed;
    shown=showHints();
    double lat,lon,alt;
    XPLMLocalToWorld(pos.x,pos.y,pos.z,&lat,&lon,&alt);
    if(!(std::abs(lat)<=90 && std::abs(lon)<=180 && std::isfinite(alt)))return false;
    const auto e=(lon-longitude)*east,n=(lat-latitude)*north;
    const int cx=int(std::round(e/region::pitch)),cy=int(std::round(n/region::pitch));
    const auto height=std::min(pos.y,pos.y+ceiling-alt);
    surfaces=0;
    auto display=[&](Marker& marker,Point p,region::Offset source) {
        double gain=1;
        if(dynamicSky){
            gain=siteGain(p);
            surface[3*surfaces]=float(std::round(source.east));
            surface[3*surfaces+1]=float(std::round(source.north));
            surface[3*surfaces+2]=float(gain);
            ++surfaces;
        }
        if(!shown){marker.clear();return true;}
        if(dynamicSky){
            const auto c=sky::evolve(day,source,elapsed,alt);
            if(c.peak*heat*gain<.08){marker.clear();return true;}
            XPLMWorldToLocal(latitude+c.n/north,longitude+c.e/east,alt,&p.x,&p.y,&p.z);
            return p.valid() && marker.place(3,p);
        }
        p.y=height;
        return marker.place(3,p);
    };
    if(!display(rings,center,anchors[0]))return false;
    size_t idx=1;
    for(auto& c:columns)if(!display(c.symbol,c.location,anchors[idx++]))return false;
    size_t used=0;
    for(int y=cy-4;y<=cy+4;y++)for(int x=cx-4;x<=cx+4;x++) {
        region::Offset p{};
        if(!region::generate(x,y,anchors,p)||std::hypot(p.east-e,p.north-n)>7000)continue;
        const double targetLon=longitude+p.east/east;
        if(std::abs(targetLon)>180)continue;
        auto& item=local[used++];
        item.source=p;
        auto& at=item.location;
        XPLMWorldToLocal(latitude+p.north/north,targetLon,alt,&at.x,&at.y,&at.z);
        if(!at.valid()||!display(item.symbol,at,p))return false;
    }
    for(size_t i=used;i<count;i++)local[i].symbol.clear();
    count=used;
    lastRefresh=pos;
    refreshed=true;
    return true;
}

float tick(float,float,int,void*) {
    torque=updraft=0;
    // Use the simulator's own sound, independent of the desktop and of XCSoar.
    // Only initialise once. A pilot who switches it off must stay muted.
    if(audioPending && !XPLMGetDatai(data.replay) && ownAircraft()){
        auto on=XPLMFindDataRef("sim/cockpit2/switches/total_energy_audio_on");
        auto cmd=XPLMFindCommand("sim/systems/total_energy_audio_toggle");
        auto avionics=XPLMFindDataRef("sim/cockpit2/switches/avionics_power_on");
        if(on && cmd && avionics && XPLMGetDatai(avionics)){
            audioPending=false;
            if(!XPLMGetDatai(on))XPLMCommandOnce(cmd);
            XPLMDebugString(XPLMGetDatai(on)?"SoaringLift: vario audio on.\n":"SoaringLift: vario audio off.\n");
        }
    }
    if (!visible) {
        if (initialized) clear();
        return -1;
    }
    if (initialized && !placed) {
        // A rapid off/on sequence can occur between successive flight loops.
        const auto requested=active;
        const auto multi=field;
        clear();
        field=multi;
        visible=true;
        active=requested;
    }
    if (!ownAircraft() || XPLMGetDatai(data.replay)) {
        clear();
        return -1;
    }
    if (XPLMGetDatai(data.paused)) return -1;
    const Point pos{XPLMGetDatad(data.px),XPLMGetDatad(data.py),XPLMGetDatad(data.pz)};
    const float now=XPLMGetDataf(data.seconds);
    if (!pos.valid() || !std::isfinite(now) || now<lastTime ||
        (initialized && separation(pos,previous)>350.0)) {
        clear(); // Also handles large teleports and local origin changes.
        return -1;
    }
    const double deltaTime=now-lastTime;
    lastTime=now;
    previous=pos;
    if (!initialized) {
        initialized=true;
        epoch=now;
        const float direction=XPLMGetDataf(now>1 && XPLMGetDataf(data.groundSpeed)>5?data.track:data.heading);
        center=ahead(pos,direction);
        if (!center.valid() || (showHints() && !rings.place(3,center))) {
            clear();
            return -1;
        }
        // Convert the same local point the field and OBJ use, once per cell.
        double altitude=0;
        XPLMLocalToWorld(center.x,center.y,center.z,&latitude,&longitude,&altitude);
        if (!(std::abs(latitude)<=90 && std::abs(longitude)<=180)) {
            clear();
            return -1;
        }
        if(field) {
            const double agl=XPLMGetDataf(data.altitude);
            if(!std::isfinite(altitude)||!std::isfinite(agl)){clear();return -1;}
            ceiling=altitude+std::max(300.,1800.-std::max(agl,0.));
            version=std::abs(latitude)<=80?1:0;
            east=north*std::cos(latitude*0.017453292519943295);
            size_t index=1;
            const auto dx=(center.x-pos.x)/800, dz=(center.z-pos.z)/800;
            for(auto& c:columns) {
                c.location={center.x+c.forward*dx-c.right*dz,center.y,center.z+c.forward*dz+c.right*dx};
                XPLMLocalToWorld(c.location.x,c.location.y,c.location.z,&c.lat,&c.lon,&altitude);
                if(!(std::abs(c.lat)<=90 && std::abs(c.lon)<=180) || (showHints() && !c.symbol.place(3,c.location))) {
                    clear();
                    return -1;
                }
                anchors[index++]={(c.lon-longitude)*east,(c.lat-latitude)*north};
            }
        }
        placed=true;
        lastSample=now;
    }

    elapsed=std::max(0.,now-epoch);
    if(!version && (dynamicSky || hints)){clear();return -1;}
    if(!showHints() && refreshed){
        for(auto& m:trail) if(m.obj)m.clear();
        pending.fill(Sample{});
    }
    if(dynamicSky && version){
        localWeather(pos,now,deltaTime);
        rotor=sky::rotor(wave,XPLMGetDataf(data.altitude),elapsed,day.wind*.514444);
        double lat,lon,msl;
        XPLMLocalToWorld(pos.x,pos.y,pos.z,&lat,&lon,&msl);
        front=sky::convergence(day,(lon-longitude)*east,(lat-latitude)*north,elapsed,msl)*heat;
    }
    if(version && !refresh(pos)){clear();return -1;}
    const bool airborne=XPLMGetDatai(data.ground)==0;
    const auto tas=XPLMGetDataf(data.airspeed);
    float watts=0,outputs[16]{};
    bool powerKnown=pureGlider || (data.power && XPLMGetDatavf(data.power,outputs,0,engineCount)==engineCount);
    for(int i=0;i<engineCount && powerKnown;++i){
        powerKnown=std::isfinite(outputs[i]);
        watts+=std::max(0.f,outputs[i]);
    }
    if (showHints() && airborne && now-lastSample>=.7f) {
        lastSample=now;
        const auto te=XPLMGetDataf(data.te)*.00508f;
        if (std::isfinite(te) && (!powerKnown || watts<300)) {
            auto& sample=pending[nextSample];
            if (sample.kind>=0 && separation(sample.point,pos)>65.) {
                if (!trail[cursor].place(sample.kind,sample.point)) {
                    clear();
                    return -1;
                }
                cursor=(cursor+1)%trail.size();
            }
            sample={pos,te>.3f?0:te<-.3f?1:2};
            nextSample=(nextSample+1)%pending.size();
        }
    }
    const auto agl=XPLMGetDataf(data.altitude);
    const auto blocked=!airborne ? Ground : !powerKnown || !std::isfinite(agl+tas) ? Unavailable :
        watts>=300 ? Motor : agl<=75 ? Low : !(tas>=18 && tas<65) ? Speed :
        !data.force || !XPLMCanWriteDataRef(data.force) ? Unavailable : Off;
    if(blocked!=Off){
        active=false;
        indicate(blocked);
        return -1;
    }
    if (!active)indicate(Markers);
    else {
        const auto mass=XPLMGetDataf(data.kg);
        if(!(mass>100 && mass<1000)){active=false;indicate(Unavailable);return -1;}
        auto sample=pos;
        bool above=false;
        if(version) {
            // Regional columns extend down to the AGL guard. Keep the final
            // 75 m taper below a common MSL ceiling, including runway starts.
            double lat,lon,alt;
            XPLMLocalToWorld(pos.x,pos.y,pos.z,&lat,&lon,&alt);
            if(!std::isfinite(alt)){active=false;indicate(Unavailable);return -1;}
            above=alt>=(dynamicSky?day.base:ceiling);
            sample.y=std::max(0.,alt-ceiling+300.);
        }
        auto contribution=[&](Point p) {
            if(version)p.y=0;
            return forwardNewtons(sample,p,mass,tas);
        };
        auto amount=contribution(center);
        if(field)for(const auto& c:columns)amount=std::max(amount,contribution(c.location));
        for(size_t i=0;i<count;i++)amount=std::max(amount,contribution(local[i].location));
        if(dynamicSky){
            double lat,lon,msl;
            XPLMLocalToWorld(pos.x,pos.y,pos.z,&lat,&lon,&msl);
            const double e=(lon-longitude)*east,n=(lat-latitude)*north;
            const double heading=XPLMGetDataf(data.heading)*sky::rad;
            const double extent=4.2*std::cos(XPLMGetDataf(data.bank)*sky::rad);
            if(!std::isfinite(e+n+msl+heading+extent)||!(mass>100 && mass<1000)){
                active=false;indicate(Unavailable);return -1;
            }
            sky::Air air;
            int index=0;
            auto include=[&](region::Offset p){
                auto core=sky::evolve(day,p,elapsed,msl);
                if(index<surfaces)core.peak*=surface[3*index+2];
                ++index;
                air.add(core,e,n,extent*std::cos(heading),
                    -extent*std::sin(heading),elapsed,day.gust);
            };
            for(auto p:anchors)include(p);
            for(size_t i=0;i<count;i++)include(local[i].source);
            const auto fade=sky::smooth((XPLMGetDataf(data.altitude)-75.)/90.);
            amount=float(std::clamp((air.w*heat+wave+rotor+front)*fade*mass*9.80665/tas,-320.,650.));
            if(data.roll && XPLMCanWriteDataRef(data.roll)){
                auto prior=XPLMGetDataf(data.roll);
                torque=std::clamp(air.moment(mass)*heat+rotor*65.,-350.,350.)*fade;
                if(std::isfinite(prior)&&torque!=0)XPLMSetDataf(data.roll,prior+float(torque));
            }
        }
        if(!std::isfinite(amount)){active=false;indicate(Unavailable);return -1;}
        if (amount!=0) {
            // X-Plane resets plugin contributions each frame. Preserve other publishers.
            float prior=XPLMGetDataf(data.force);
            if (!std::isfinite(prior)){active=false;indicate(Unavailable);return -1;}
            XPLMSetDataf(data.force,prior-amount);
        }
        updraft=amount*tas/(mass*9.80665);
        indicate(updraft>.05 ? Rising : updraft<-.05 ? Sink : above ? Ceiling : Neutral);
    }
    return -1;
}
void stop() {
    if(enabled)XPLMUnregisterCommandHandler(toggleCmd,togglePractice,1,nullptr);
    if (enabled) XPLMUnregisterFlightLoopCallback(tick,nullptr);
    enabled=false;
    unload();
    if(probe){XPLMDestroyProbe(probe);probe=nullptr;}
}
} // namespace

PLUGIN_API int XPluginStart(char* name,char* signature,char* desc) {
    XPLMEnableFeature("XPLM_USE_NATIVE_PATHS",1);
    char file[2048]{},root[2048]{};
    XPLMGetSystemPath(root);
    simulator.clear();
    simulator=relativePath(root);
    if(!simulator.empty() && simulator.back()!='/')simulator+='/';
    XPLMGetPluginInfo(XPLMGetMyID(),nullptr,file,nullptr,nullptr);
    const std::string own=relativePath(file);
    globalScope=own.starts_with("Resources/plugins/");
    strcpy_s(name,256,globalScope?"Soaring Lab Weather":"SoaringLift");
    strcpy_s(signature,256,globalScope?globalId:"com.soaringlab.js3.lift");
    strcpy_s(desc,256,"Glider weather, energy trail and optional practice lift.");
    delegated=!globalScope && XPLMFindPluginBySignature(globalId)!=XPLM_NO_PLUGIN_ID;
    if(delegated){
        XPLMDebugString("SoaringLift: using global Soaring Lab Weather.\n");
        return 1;
    }
    glider=XPLMFindDataRef("sim/aircraft2/metadata/is_glider");
    engines=XPLMFindDataRef("sim/aircraft/engine/acf_num_engines");
    if(globalScope && (!glider || !engines))return 0;
    if (!data.init()) return 0;
    for(auto& s:settings){
        const auto path=std::string("soaringlab/lift/")+s.name;
        s.ref=XPLMRegisterDataAccessor(path.c_str(),xplmType_Int,1,readSetting,writeSetting,
            nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,&s,&s);
        if(!s.ref){unregisterRefs();return 0;}
    }
    zLevels=XPLMFindDataRef("sim/weather/region/atmosphere_alt_levels_m");
    temps=XPLMFindDataRef("sim/weather/region/temperatures_aloft_deg_c");
    windNow=XPLMFindDataRef("sim/weather/aircraft/wind_now_speed_msc");
    windFrom=XPLMFindDataRef("sim/weather/aircraft/wind_now_direction_degt");
    sun=XPLMFindDataRef("sim/graphics/scenery/sun_pitch_degrees");
    sunBearing=XPLMFindDataRef("sim/graphics/scenery/sun_heading_degrees");
    surfaceRef=XPLMRegisterDataAccessor("soaringlab/lift/surface",xplmType_FloatArray,0,
        nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,readSurface,nullptr,
        nullptr,nullptr,surface.data(),nullptr);
    rotorRef=registerDegrees("soaringlab/lift/rotor_ms",rotor);
    frontRef=registerDegrees("soaringlab/lift/front_ms",front);
    heatRef=registerDegrees("soaringlab/lift/heat",heat);
    waveRef=registerDegrees("soaringlab/lift/lee_ms",wave);
    elapsedRef=registerDegrees("soaringlab/lift/elapsed",elapsed);
    updraftRef=registerDegrees("soaringlab/lift/updraft",updraft);
    torqueRef=registerDegrees("soaringlab/lift/roll_nm",torque);
    if(!surfaceRef||!rotorRef||!frontRef||!heatRef||!waveRef||!elapsedRef||!updraftRef||!torqueRef){unregisterRefs();return 0;}
    showRef=registerSwitch("soaringlab/lift/visible",visible);
    indicationRef=XPLMRegisterDataAccessor("soaringlab/lift/indication",xplmType_Int,0,
        readIndication,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,
        nullptr,nullptr,nullptr,nullptr,&indication,nullptr);
    toggleCmd=XPLMCreateCommand("soaringlab/lift/toggle","Soaring Lab - toggle practice lift or markers");
    activeRef=registerSwitch("soaringlab/lift/active",active);
    placedRef=XPLMRegisterDataAccessor("soaringlab/lift/placed",xplmType_Int,0,
        readSwitch,nullptr,nullptr,nullptr,nullptr,nullptr,
        nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,&placed,nullptr);
    latRef=registerDegrees("soaringlab/lift/latitude",latitude);
    lonRef=registerDegrees("soaringlab/lift/longitude",longitude);
    fieldRef=registerSwitch("soaringlab/lift/field",field);
    regionRef=registerDegrees("soaringlab/lift/region_version",version);
    topRef=registerDegrees("soaringlab/lift/ceiling_m",ceiling);
    int number=1;
    for(auto& c:columns) {
        const auto base="soaringlab/lift/cell"+std::to_string(++number);
        c.latRef=registerDegrees((base+"/latitude").c_str(),c.lat);
        c.lonRef=registerDegrees((base+"/longitude").c_str(),c.lon);
        if(!c.latRef || !c.lonRef) {unregisterRefs();return 0;}
    }
    if (!toggleCmd || !indicationRef || !showRef || !activeRef || !placedRef || !latRef || !lonRef || !fieldRef || !regionRef || !topRef) {
        unregisterRefs();
        return 0;
    }
    return 1;
}
PLUGIN_API int XPluginEnable() {
    if(delegated)return 1;
    if (enabled) return 1;
    try {
        if (!load()) {unload(); return 0;}
    } catch (...) {unload(); return 0;}
    probe=XPLMCreateProbe(xplm_ProbeY);
    audioPending=true;
    XPLMRegisterCommandHandler(toggleCmd,togglePractice,1,nullptr);
    XPLMRegisterFlightLoopCallback(tick,-1,nullptr);
    enabled=true;
    return 1;
}
PLUGIN_API void XPluginDisable() {if(!delegated)stop();}
PLUGIN_API void XPluginStop() {
    if(delegated)return;
    stop();
    unregisterRefs();
}
PLUGIN_API void XPluginReceiveMessage(XPLMPluginID from,int msg,void* index) {
    if (!delegated && from==XPLM_PLUGIN_XPLANE && ((!index && (msg==XPLM_MSG_PLANE_UNLOADED ||
        msg==XPLM_MSG_PLANE_LOADED)) || msg==XPLM_MSG_PLANE_CRASHED)){
        clear();
        dynamicSky=hints=0;
        audioPending=msg==XPLM_MSG_PLANE_LOADED;
    }
}
