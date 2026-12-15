#pragma once
#include <XPLMProcessing.h>
#include <XPLMPlanes.h>
#include <XPLMMenus.h>
#include <array>
#include <cmath>
#include <deque>
#include <ctime>
#include <string>
#include <algorithm>
#include <numbers>

namespace nav {
namespace fs=std::filesystem;
struct Sample {
    double lat{},lon{},alt{},clock{},utc{},ias{},gs{},tas{},te{},track{},agl{},pressure{},wind{},from{},mass{},water{},temp{},soc{},bank{},alpha{};
    bool paused{},on{},dump{};
};
inline Sample state;
inline std::deque<Sample> history;
inline std::shared_ptr<panel::Pixels> display;
inline bool nativeOnly=false,systems=false;
inline std::string notice;
inline ULONGLONG until=0;
inline void report(const char* text){
    notice=text;until=GetTickCount64()+5500;
    XPLMDebugString(("SoaringPanel: "+notice+"\n").c_str());
}
inline XPLMDataRef ref(const char* key){return XPLMFindDataRef(key);}
inline float scalar(const char* key){
    auto r=ref(key);
    return r?XPLMGetDataf(r):0;
}
inline bool sample(){
    auto lat=ref("sim/flightmodel/position/latitude"),lon=ref("sim/flightmodel/position/longitude");
    auto alt=ref("sim/flightmodel/position/elevation");
    auto avionics=ref("sim/cockpit2/switches/avionics_power_on");
    if(!lat||!lon||!alt||!avionics)return false;
    Sample s;
    s.on=XPLMGetDatai(avionics)!=0;
    s.paused=XPLMGetDatai(ref("sim/time/paused"))!=0;
    s.lat=XPLMGetDatad(lat);s.lon=XPLMGetDatad(lon);s.alt=XPLMGetDatad(alt);
    s.clock=scalar("sim/time/total_flight_time_sec");
    s.utc=scalar("sim/time/zulu_time_sec");
    s.ias=scalar("sim/flightmodel/position/indicated_airspeed")*1.852;
    s.gs=scalar("sim/flightmodel/position/groundspeed");
    s.tas=scalar("sim/flightmodel/position/true_airspeed");
    s.te=scalar("sim/cockpit2/gauges/indicators/total_energy_fpm")*.00508;
    s.track=scalar("sim/flightmodel/position/hpath");
    s.agl=scalar("sim/flightmodel/position/y_agl");
    s.pressure=scalar("sim/flightmodel2/position/pressure_altitude")*.3048;
    s.wind=scalar("sim/weather/aircraft/wind_now_speed_msc");
    s.from=scalar("sim/weather/aircraft/wind_now_direction_degt");
    s.mass=scalar("sim/flightmodel/weight/m_total");
    s.water=scalar("soaringlab/water/kg");
    s.dump=scalar("soaringlab/water/draining")>.5;
    s.soc=scalar("soaringlab/res/battery_percent");
    s.temp=scalar("soaringlab/res/temperature_c");
    if(auto engines=ref("sim/aircraft/engine/acf_num_engines"); engines && !XPLMGetDatai(engines))s.temp=0;
    s.bank=scalar("sim/flightmodel/position/phi");
    s.alpha=scalar("sim/flightmodel/position/alpha");
    if(!std::isfinite(s.lat+s.lon+s.alt+s.utc+s.clock+s.ias+s.gs+s.tas+s.track+s.te+s.agl+s.pressure+
        s.wind+s.from+s.mass+s.water+s.temp+s.soc+s.bank+s.alpha)||fabs(s.lat)>90||fabs(s.lon)>180)return false;
    if(!history.empty()){
        auto& last=history.back();
        if(s.clock<last.clock||s.clock-last.clock>10||fabs(s.lat-last.lat)>.01||fabs(s.lon-last.lon)>.02)history.clear();
    }
    if(history.empty()||(!s.paused&&s.clock-history.back().clock>=.85))history.push_back(s);
    while(history.size()>180)history.pop_front();
    state=s;
    return true;
}
inline std::string sentence(std::string body){
    unsigned check=0;for(auto c:body)check^=c;
    char end[8];sprintf_s(end,"*%02X\r\n",check);
    return "$"+body+end;
}
inline std::string coordinate(double x,bool latitude){
    const auto m=std::llround(fabs(x)*6000000.);
    char t[40];sprintf_s(t,"%0*d%02d.%05d,%c",latitude?2:3,int(m/6000000),int(m/100000%60),int(m%100000),
        latitude?(x<0?'S':'N'):(x<0?'W':'E'));
    return t;
}
inline std::string nmea(const Sample& s){
    using namespace std::chrono;
    const auto day=floor<days>(system_clock::now());
    year_month_day date{sys_days{year_month_day(day).year()/January/1}+days{XPLMGetDatai(ref("sim/time/local_date_days"))}};
    const int t=int(s.utc*1000)%86400000;
    char stamp[24],buf[200];
    sprintf_s(stamp,"%02d%02d%02d.%03d",t/3600000,t/60000%60,t/1000%60,t%1000);
    const auto fix=std::string(stamp)+","+coordinate(s.lat,true)+","+coordinate(s.lon,false);
    sprintf_s(buf,"GPGGA,%s,1,08,1.0,%.1f,M,,M,,",fix.c_str(),s.alt);
    auto out=sentence(buf);
    sprintf_s(buf,"GPRMC,%s,A,%s,%s,%.2f,%.2f,%02u%02u%02d,,,A",stamp,coordinate(s.lat,true).c_str(),
        coordinate(s.lon,false).c_str(),s.gs/.51444444,fmod(s.track+360.,360.),unsigned(date.day()),unsigned(date.month()),int(date.year())%100);
    out+=sentence(buf);
    sprintf_s(buf,"LXWP0,N,%.2f,%.1f,%.2f,,,,,,,,",s.tas*3.6,s.pressure,s.te);
    return out+sentence(buf);
}
// Aircraft and desktop profiles have independent device settings and polars.
// Reuse only existing map files. Never import the desktop device or ASK 21 polar.
inline std::string regionalMap(const fs::path& lab,const Sample& s,const std::string& prior){
    const auto name=fs::path(reinterpret_cast<const char8_t*>(prior.c_str())).filename();
    if(!prior.empty() && name!=L"AUS_ADELAIDE.xcm" && name!=L"ALPS.xcm")return prior;
    const wchar_t* region=nullptr;
    if(fabs(s.lat+34.9)<2 && fabs(s.lon-138.5)<2)region=L"AUS_ADELAIDE.xcm";
    if(fabs(s.lat-45.7)<2 && fabs(s.lon-7.37)<3)region=L"ALPS.xcm";
    if(region){
        for(auto folder:{L"AircraftData",L"XCSoarData"}){
            const auto candidate=lab/folder/L"maps"/region;
            std::error_code ec;
            if(fs::is_regular_file(candidate,ec)){
                auto utf=candidate.u8string();
                return std::string(reinterpret_cast<const char*>(utf.data()),utf.size());
            }
        }
    }
    return prior;
}
// The aircraft hosts its own loopback-only LX stream. No HTTP or companion
// process is involved. Never block X-Plane waiting for a client.
struct Link {
    SOCKET server=INVALID_SOCKET,client=INVALID_SOCKET;
    HANDLE process=nullptr;
    bool wsa=false;
    double sent=-1;
    std::string pending;
    void reset(){
        if(client!=INVALID_SOCKET)closesocket(client);
        client=INVALID_SOCKET;sent=-1;pending.clear();
    }
    void close(){
        reset();
        panel::localPid=0;
        if(server!=INVALID_SOCKET)closesocket(server);
        server=INVALID_SOCKET;
        if(wsa)WSACleanup();
        wsa=false;
        if(process){CloseHandle(process);process=nullptr;}
    }
    bool open(const fs::path& dir,bool automatic){
        if(process&&WaitForSingleObject(process,0)==WAIT_TIMEOUT){nativeOnly=false;return true;}
        close();
        auto exe=dir/L"XCSoar.exe";
        if(!fs::is_regular_file(exe))return false;
        wchar_t root[32768];auto size=GetEnvironmentVariableW(L"LOCALAPPDATA",root,32768);
        if(!size||size>=32768)return false;
        auto data=fs::path(root)/L"SoaringLab"/L"AircraftData";
        fs::create_directories(data/L"profiles");
        auto profile=data/L"profiles"/L"JS3.prf";
        WSADATA info{};
        if(WSAStartup(MAKEWORD(2,2),&info))return false;
        wsa=true;
        server=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);
        sockaddr_in addr{};addr.sin_family=AF_INET;addr.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
        // Reconnect on demand after changing aircraft. Only adopt the process
        // we launched from this package, including its original creation time.
        auto session=data/L"JS3.session";
        DWORD pid=0,low=0,high=0;unsigned port=0;
        FILETIME birth{},end{},cpu{},user{};
        if(std::ifstream(session)>>pid>>port>>low>>high && pid && port>=1024 && port<=65535){
            auto prior=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,pid);
            if(prior){
                wchar_t image[32768];DWORD count=32768;
                if(WaitForSingleObject(prior,0)==WAIT_TIMEOUT &&
                   GetProcessTimes(prior,&birth,&end,&cpu,&user)&&birth.dwLowDateTime==low&&birth.dwHighDateTime==high&&
                   QueryFullProcessImageNameW(prior,0,image,&count)&&!_wcsicmp(image,exe.c_str())){
                    process=prior;
                    addr.sin_port=htons(static_cast<u_short>(port));
                }else CloseHandle(prior);
            }
        }
        u_long mode=1;int len=sizeof(addr);
        if(server==INVALID_SOCKET||bind(server,reinterpret_cast<sockaddr*>(&addr),len)||
            getsockname(server,reinterpret_cast<sockaddr*>(&addr),&len)||listen(server,1)||ioctlsocket(server,FIONBIO,&mode))return false;
        if(process){panel::localPid=pid;nativeOnly=false;return true;}
        const std::string defaults="DeviceA=\"LX\"\nPortType=\"tcp_client\"\nPortIPAddress=\"127.0.0.1\"\nPortEnabled=\"1\"\nPortTCPPort=\""+
            std::to_string(ntohs(addr.sin_port))+"\"\nPortSyncFromDevice=\"0\"\nPortSyncToDevice=\"0\"\n";
        std::string body,priorMap;
        if(fs::exists(profile)){
            std::ifstream in(profile);
            if(!in)return false;
            std::string line;
            while(std::getline(in,line)){
                if(line.starts_with("MapFile=\"") && line.ends_with('"') && line.size()>=10){
                    priorMap=line.substr(9,line.size()-10);
                    continue;
                }
                auto i=line.find('=');
                if(i==std::string::npos||("\n"+defaults).find("\n"+line.substr(0,i+1))==std::string::npos)body+=line+"\n";
            }
            if(in.bad())return false;
        }else body="AircraftType=\"JS3 Rapture 18m\"\nPolarName=\"JS-3 (18m)\"\nPolarInformation=\"398,158,100,-0.55,130,-0.72,160,-1.12,9.95,57.5\"\nHideQuickGuideDialogOnStartup=\"1\"\nAutoLogger=\"2\"\n";
        const auto map=regionalMap(data.parent_path(),state,priorMap);
        if(!map.empty())body+="MapFile=\""+map+"\"\n";
        if(body.find("LastSeenNewsVersion=")==std::string::npos)body+="LastSeenNewsVersion=\"7.46.1\"\n";
        auto tmp=profile;tmp+=L".tmp";
        std::ofstream file(tmp);
        file<<body<<defaults;file.close();
        if(!file||!MoveFileExW(tmp.c_str(),profile.c_str(),MOVEFILE_REPLACE_EXISTING))return false;
        auto cmd=L"\""+exe.wstring()+L"\" \"-datapath="+data.wstring()+L"\" \"-profile="+profile.wstring()+L"\" -fly -640x960";
        STARTUPINFOW si{};si.cb=sizeof(si);PROCESS_INFORMATION pi{};
        if(automatic){si.dwFlags=STARTF_USESHOWWINDOW;si.wShowWindow=SW_SHOWNOACTIVATE;}
        if(!CreateProcessW(exe.c_str(),cmd.data(),nullptr,nullptr,FALSE,0,nullptr,dir.c_str(),&si,&pi))return false;
        CloseHandle(pi.hThread);process=pi.hProcess;panel::localPid=pi.dwProcessId;
        if(GetProcessTimes(process,&birth,&end,&cpu,&user)){
            std::ofstream(session)<<pi.dwProcessId<<' '<<ntohs(addr.sin_port)<<' '<<birth.dwLowDateTime<<' '<<birth.dwHighDateTime;
        }
        nativeOnly=false;return true;
    }
    void step(){
        if(!process)return;
        if(WaitForSingleObject(process,0)!=WAIT_TIMEOUT){close();report("XCSoar closed");return;}
        if(client==INVALID_SOCKET){
            client=accept(server,nullptr,nullptr);
            if(client==INVALID_SOCKET)return;
            u_long mode=1;
            if(ioctlsocket(client,FIONBIO,&mode)){reset();return;}
            report("LX stream connected");
        }
        char temp[512];
        int ret=recv(client,temp,sizeof(temp),0);
        if(!ret||(ret<0&&WSAGetLastError()!=WSAEWOULDBLOCK)){reset();return;}
        if(pending.empty()&&state.on&&(sent<0||state.clock<sent||state.clock-sent>=.45)){
            pending=nmea(state);sent=state.clock;
        }
        if(!pending.empty()){
            ret=send(client,pending.c_str(),int(pending.size()),0);
            if(ret>0)pending.erase(0,ret);
            else if(ret==0||WSAGetLastError()!=WSAEWOULDBLOCK)reset();
        }
    }
};
inline Link link;
}
