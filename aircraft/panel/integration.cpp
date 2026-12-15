// Windows integration test. Run from the repository root after packaging.
// Use an isolated profile and only ever close the client this test started.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <winsock2.h>
#include "capture.h"
#include <iostream>
#include <XPLMDataAccess.h>
#include <XPLMUtilities.h>
#include <XPLMProcessing.h>
#include <XPLMPlanes.h>
#include <XPLMMenus.h>
// Substitute only the simulator clock and diagnostic sink used by Link.
#define XPLMGetDatai(ref) 30
#define XPLMDebugString(s) (std::cout << (s) << std::flush)
#include "navigation.h"

namespace fs=std::filesystem;
using namespace std::chrono_literals;
void check(bool ok,const char* reason){if(!ok)throw std::runtime_error(reason);}
int main(){
    auto& link=nav::link;
    DWORD own=0;
    int result=1;
    try{
        const auto exe=fs::absolute("aircraft/JS3/Avionics");
        const auto test=fs::absolute(".sandbox/panel")/std::to_wstring(GetTickCount64());
        const auto lab=test/"SoaringLab";
        wchar_t root[32768]{};
        auto length=GetEnvironmentVariableW(L"LOCALAPPDATA",root,32768);
        check(length && length<32768,"Missing LOCALAPPDATA");
        const auto source=fs::path(root)/"SoaringLab";
        check(fs::create_directory(test),"Test path exists");
        fs::create_directories(lab/"AircraftData/profiles");
        fs::create_directories(lab/"XCSoarData/maps");
        const auto profile=fs::path("AircraftData/profiles/JS3.prf");
        const auto map=fs::path("XCSoarData/maps/AUS_ADELAIDE.xcm");
        fs::copy_file(source/map,lab/map);
        fs::copy_file(source/profile,lab/profile);
        check(SetEnvironmentVariableW(L"LOCALAPPDATA",test.c_str())!=0,"Isolated profile");
        auto& s=nav::state;
        s.lat=-34.945;s.lon=138.53;s.on=true;s.alt=s.pressure=1150;s.gs=s.tas=26;
        s.track=80;s.utc=36000;
        check(fs::equivalent(nav::regionalMap(lab,s,""),lab/map),"Adelaide map");
        check(nav::regionalMap(lab,s,"custom.xcm")=="custom.xcm","Pilot map");
        check(link.open(exe,true),"Launch failed");
        own=panel::localPid.load();
        check(own!=0,"No client");
        panel::Feed feed;
        std::jthread worker(panel::capture,&feed);
        auto wait=[&](auto ready,int seconds,const char* why){
            auto start=GetTickCount64();
            while(GetTickCount64()-start<seconds*1000ULL){
                s.clock+=.1;s.utc+=.1;s.lon+=.000028;
                link.step();
                if(ready())return;
                std::this_thread::sleep_for(100ms);
            }
            throw std::runtime_error(why);
        };
        wait([&]{return link.sent>1 && feed.read();},30,"Missing LX connection or pixels");
        auto frame=feed.read();
        std::cout<<"Live client "<<frame->width<<" x "<<frame->height<<std::endl;
        panel::Target target;
        check(target.find()&&target.pid==own,"Client identity mismatch");
        ShowWindowAsync(target.hwnd,SW_MINIMIZE);
        wait([&]{return target.minimized()&&!feed.read();},6,"Minimize did not clear mirror");
        target.restore();
        wait([&]{return target.authorized()&&feed.read();},12,"Restore failed");
        std::cout<<"Minimize and restore passed"<<std::endl;
        link.close();
        const auto before=s.clock;
        check(link.open(exe,true)&&panel::localPid.load()==own,"Aircraft reload or PID reuse failed");
        wait([&]{return link.sent>before+.6 && feed.read()!=frame && feed.read();},50,"Reconnect failed");
        std::cout<<"Reload restored original client and moving LX stream"<<std::endl;
        result=0;
    }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;}
    if(own && link.process && GetProcessId(link.process)==own){
        panel::Target target;
        if(target.locate()&&target.pid==own&&target.hwnd){
            PostMessageW(target.hwnd,WM_CLOSE,0,0);
            WaitForSingleObject(link.process,4000);
        }
    }
    link.close();
    return result;
}
