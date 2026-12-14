// Aircraft-local training display for the Soaring Lab JS3 and JS3 RES.
#include "cell.h"
#include "region.h"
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
struct Inputs {
    Ref px, py, pz, track, heading, groundSpeed, airspeed, kg, altitude, ground;
    Ref replay, paused, seconds, te, force, power;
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
        power=XPLMFindDataRef("sim/flightmodel/engine/ENGN_power");
        return ok;
    }
} data;

Ref showRef=nullptr, activeRef=nullptr;
Ref placedRef=nullptr, latRef=nullptr, lonRef=nullptr;
bool enabled=false, visible=false, active=false;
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
struct Nearby { Point location{}; Marker symbol{}; };
std::array<Nearby,81> local{};
size_t count=0;
Point lastRefresh{};
bool refreshed=false;
Point center{}, previous{};
float lastSample=0,lastTime=0;
std::string directory;
std::string simulator;
bool pureGlider=false;

// Both XPLMGetPluginInfo and XPLMGetNthAircraftModel can supply absolute paths.
// XPLMLoadObject requires an X-System-relative path.
const char* relativePath(char* p) {
    for (char* sep=p; *sep; ++sep) if (*sep=='\\') *sep='/';
    if (!simulator.empty() && !_strnicmp(p,simulator.c_str(),simulator.size()))
        return p+simulator.size();
    return p[0]=='.' && p[1]=='/' ? p+2 : p;
}

bool ownAircraft() {
    char file[512]{}, path[2048]{};
    XPLMGetNthAircraftModel(0,file,path);
    pureGlider=!_stricmp(file,"JS3.acf");
    if (!pureGlider && _stricmp(file,"JS3_RES.acf")) return false;
    auto name=relativePath(path);
    auto end=std::strrchr(path,'/');
    if (!end) return false;
    end[1]=0;
    return _stricmp(name,directory.c_str())==0;
}

void clear() {
    field=false;
    version=ceiling=0;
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
    auto aircraft=folder.find_last_of("/\\",folder.size()-2);
    if (aircraft==std::string::npos || aircraft<2) return false;
    aircraft=folder.find_last_of("/\\",aircraft-1);
    if (aircraft==std::string::npos) return false;
    directory=folder.substr(0,aircraft+1);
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
    if (!enabled) return;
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
    if(refreshed && separation(pos,lastRefresh)<200) return true;
    double lat,lon,alt;
    XPLMLocalToWorld(pos.x,pos.y,pos.z,&lat,&lon,&alt);
    if(!(std::abs(lat)<=90 && std::abs(lon)<=180 && std::isfinite(alt)))return false;
    const auto e=(lon-longitude)*east,n=(lat-latitude)*north;
    const int cx=int(std::round(e/region::pitch)),cy=int(std::round(n/region::pitch));
    const auto height=std::min(pos.y,pos.y+ceiling-alt);
    auto display=[&](Marker& marker,Point p) {
        p.y=height;
        return marker.place(3,p);
    };
    if(!display(rings,center))return false;
    for(auto& c:columns)if(!display(c.symbol,c.location))return false;
    size_t used=0;
    for(int y=cy-4;y<=cy+4;y++)for(int x=cx-4;x<=cx+4;x++) {
        region::Offset p{};
        if(!region::generate(x,y,anchors,p)||std::hypot(p.east-e,p.north-n)>7000)continue;
        const double targetLon=longitude+p.east/east;
        if(std::abs(targetLon)>180)continue;
        auto& item=local[used++];
        auto& at=item.location;
        XPLMWorldToLocal(latitude+p.north/north,targetLon,alt,&at.x,&at.y,&at.z);
        if(!at.valid()||!display(item.symbol,at))return false;
    }
    for(size_t i=used;i<count;i++)local[i].symbol.clear();
    count=used;
    lastRefresh=pos;
    refreshed=true;
    return true;
}

float tick(float,float,int,void*) {
    if (!visible) {
        if (rings.obj) clear();
        return -1;
    }
    if (rings.obj && !placed) {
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
        (rings.obj && separation(pos,previous)>350.0)) {
        clear(); // Also handles large teleports and local origin changes.
        return -1;
    }
    lastTime=now;
    previous=pos;
    if (!rings.obj) {
        const float direction=XPLMGetDataf(now>1 && XPLMGetDataf(data.groundSpeed)>5?data.track:data.heading);
        center=ahead(pos,direction);
        if (!center.valid() || !rings.place(3,center)) {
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
                if(!(std::abs(c.lat)<=90 && std::abs(c.lon)<=180) || !c.symbol.place(3,c.location)) {
                    clear();
                    return -1;
                }
                anchors[index++]={(c.lon-longitude)*east,(c.lat-latitude)*north};
            }
        }
        placed=true;
        lastSample=now;
    }

    if(version && !refresh(pos)){clear();return -1;}
    const bool airborne=XPLMGetDatai(data.ground)==0;
    const auto tas=XPLMGetDataf(data.airspeed);
    float watts=0;
    const bool powerKnown=pureGlider || (data.power && XPLMGetDatavf(data.power,&watts,0,1)==1 && std::isfinite(watts));
    if (airborne && now-lastSample>=.7f) {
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
    if (active) {
        if (!airborne || !powerKnown || watts>=300 || !(tas>=18 && tas<65) ||
            !(XPLMGetDataf(data.altitude)>75) || !data.force || !XPLMCanWriteDataRef(data.force)) {
            active=false;
            return -1;
        }
        const auto mass=XPLMGetDataf(data.kg);
        auto sample=pos;
        if(version) {
            // Regional columns extend down to the AGL guard. Keep the final
            // 75 m taper below a common MSL ceiling, including runway starts.
            double lat,lon,alt;
            XPLMLocalToWorld(pos.x,pos.y,pos.z,&lat,&lon,&alt);
            if(!std::isfinite(alt)){active=false;return -1;}
            sample.y=std::max(0.,alt-ceiling+300.);
        }
        auto contribution=[&](Point p) {
            if(version)p.y=0;
            return forwardNewtons(sample,p,mass,tas);
        };
        auto amount=contribution(center);
        if(field)for(const auto& c:columns)amount=std::max(amount,contribution(c.location));
        for(size_t i=0;i<count;i++)amount=std::max(amount,contribution(local[i].location));
        if (amount>0) {
            // X-Plane resets plugin contributions each frame. Preserve other publishers.
            float prior=XPLMGetDataf(data.force);
            if (std::isfinite(prior)) XPLMSetDataf(data.force,prior-amount);
        }
    }
    return -1;
}
void stop() {
    if (enabled) XPLMUnregisterFlightLoopCallback(tick,nullptr);
    enabled=false;
    unload();
}
} // namespace

PLUGIN_API int XPluginStart(char* name,char* signature,char* desc) {
    strcpy_s(name,256,"SoaringLift");
    strcpy_s(signature,256,"com.soaringlab.js3.lift");
    strcpy_s(desc,256,"JS3 measured energy trail and optional practice updraft.");
    XPLMEnableFeature("XPLM_USE_NATIVE_PATHS",1);
    if (!data.init()) return 0;
    showRef=registerSwitch("soaringlab/lift/visible",visible);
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
    if (!showRef || !activeRef || !placedRef || !latRef || !lonRef || !fieldRef || !regionRef || !topRef) {
        unregisterRefs();
        return 0;
    }
    return 1;
}
PLUGIN_API int XPluginEnable() {
    if (enabled) return 1;
    try {
        if (!load()) {unload(); return 0;}
    } catch (...) {unload(); return 0;}
    XPLMRegisterFlightLoopCallback(tick,-1,nullptr);
    enabled=true;
    return 1;
}
PLUGIN_API void XPluginDisable() {stop();}
PLUGIN_API void XPluginStop() {
    stop();
    unregisterRefs();
}
PLUGIN_API void XPluginReceiveMessage(XPLMPluginID from,int msg,void* index) {
    if (from==XPLM_PLUGIN_XPLANE && ((!index && (msg==XPLM_MSG_PLANE_UNLOADED ||
        msg==XPLM_MSG_PLANE_LOADED)) || msg==XPLM_MSG_PLANE_CRASHED)) clear();
}
