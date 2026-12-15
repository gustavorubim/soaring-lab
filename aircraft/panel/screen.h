#pragma once
#include "navigation.h"
namespace nav {
constexpr COLORREF ink=RGB(9,23,33),tile=RGB(21,43,56),white=RGB(244,251,252),
    dim=RGB(163,194,207),mint=RGB(72,238,180),gold=RGB(255,186,91),grid=RGB(49,81,92);
struct Canvas {
    HDC dc=CreateCompatibleDC(nullptr);
    HBITMAP bitmap{};
    HGDIOBJ old{};
    void* pixels{};
    Canvas(){
        BITMAPINFO b{};b.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
        b.bmiHeader.biWidth=600;b.bmiHeader.biHeight=-900;b.bmiHeader.biPlanes=1;b.bmiHeader.biBitCount=32;
        bitmap=CreateDIBSection(dc,&b,DIB_RGB_COLORS,&pixels,nullptr,0);
        old=SelectObject(dc,bitmap);
        SetBkMode(dc,TRANSPARENT);
    }
    ~Canvas(){SelectObject(dc,old);DeleteObject(bitmap);DeleteDC(dc);}
    void box(int x,int y,int w,int h,COLORREF color){
        RECT r{x,y,x+w,y+h};SetDCBrushColor(dc,color);FillRect(dc,&r,(HBRUSH)GetStockObject(DC_BRUSH));
    }
    void line(int x,int y,int u,int v,COLORREF color,int w=2){
        HPEN p=CreatePen(PS_SOLID,w,color);auto before=SelectObject(dc,p);
        MoveToEx(dc,x,y,nullptr);LineTo(dc,u,v);SelectObject(dc,before);DeleteObject(p);
    }
    void label(int x,int y,int h,COLORREF color,const std::string& str,bool center=false){
        auto f=CreateFontA(-h,0,0,0,FW_SEMIBOLD,0,0,0,DEFAULT_CHARSET,0,0,ANTIALIASED_QUALITY,0,"Segoe UI");
        auto before=SelectObject(dc,f);
        SetTextColor(dc,color);SetTextAlign(dc,center?TA_CENTER:TA_LEFT);
        TextOutA(dc,x,y,str.c_str(),int(str.size()));SelectObject(dc,before);DeleteObject(f);
    }
    void ring(int x,int y,int r,COLORREF c){
        auto p=CreatePen(PS_SOLID,2,c);auto prev=SelectObject(dc,p);
        auto brush=SelectObject(dc,GetStockObject(HOLLOW_BRUSH));
        Ellipse(dc,x-r,y-r,x+r,y+r);
        SelectObject(dc,prev);SelectObject(dc,brush);DeleteObject(p);
    }
};
inline std::string num(double x,const char* fmt="%.0f"){
    char s[64];sprintf_s(s,fmt,x);return s;
}
inline bool recording=false;
inline bool autoPending=true;
inline ULONGLONG poweredSince=0;
inline void openComputer(bool automatic){
    autoPending=false;
    nativeOnly=false;
    systems=false;
    try{
        panel::Target active;
        if(!active.locate()){
            char path[2048]{};
            XPLMGetPluginInfo(XPLMGetMyID(),nullptr,path,nullptr,nullptr);
            auto dir=fs::path(reinterpret_cast<const char8_t*>(path)).parent_path().parent_path().parent_path().parent_path()/L"Avionics";
            if(!link.open(dir,automatic)){
                link.close();report("XCSoar unavailable - check Avionics");return;
            }
            active.locate();
        }
        if(!automatic)active.restore();
        report("Connecting XCSoar");
    }catch(...){link.close();report("Unable to start XCSoar");}
}
inline void render(bool valid){
    Canvas c;if(!c.pixels)return;
    const auto& s=state;
    c.box(0,0,600,900,ink);
    if(!valid)c.label(300,417,34,gold,"NO FLIGHT DATA",true);
    else if(s.on){
        c.box(0,0,600,65,tile);
        c.label(22,11,34,white,systems?"JS3   /   SYSTEMS":"JS3   /   FLIGHT");
        c.label(394,15,26,s.paused?gold:mint,s.paused?"PAUSED":recording?"REC":"LIVE");
        c.label(504,15,27,white,num(fmod(s.track+360,360),"%03.0f")+"\xb0");
        auto metric=[&](int x,int y,const char* title,std::string value,COLORREF col=white){
            c.label(x,y,25,dim,title);c.label(x,y+24,62,col,value);
        };
        metric(20,79,"IAS  km/h",num(s.ias));
        metric(200,79,"MSL  m",num(s.alt));
        metric(405,79,"VARIO  m/s",num(s.te,"%+.1f"),s.te>=0?mint:gold);
        c.box(16,194,568,430,tile);
        if(!systems){
            // North-up plot of actual total energy samples relative to the glider.
            c.line(26,409,574,409,grid);c.line(300,200,300,615,grid);
            for(int r:{60,120,180})c.ring(300,409,r,grid);
            c.label(27,207,23,dim,"TE    /    500 m");c.label(300,197,23,white,"N",true);
            constexpr double rad=std::numbers::pi/180.;
            int prevX=0,prevY=0;
            for(auto& pt:history){
                int x=300+int((pt.lon-s.lon)*111195*.24*cos(rad*s.lat)),y=409-int((pt.lat-s.lat)*111195*.24);
                if(x<25||x>575||y<207||y>615){prevX=0;continue;}
                if(prevX)c.line(prevX,prevY,x,y,pt.te>.2?mint:pt.te<-.2?gold:dim,7);
                prevX=x;prevY=y;
            }
            const double a=s.track*rad;
            auto arm=[&](int x,int y,int u,int v){c.line(300+int(x*cos(a)-y*sin(a)),409+int(x*sin(a)+y*cos(a)),
                300+int(u*cos(a)-v*sin(a)),409+int(u*sin(a)+v*cos(a)),white,6);};
            arm(0,-19,0,24);arm(-30,0,30,0);arm(-10,21,10,21);
            c.label(30,578,25,white,"WIND   "+num(s.from,"%03.0f")+"\xb0"+"    "+num(s.wind*1.94384)+" kt");
            c.label(391,578,25,mint,"GS   "+num(s.gs*3.6)+" km/h");
            c.label(21,640,23,dim,"TOTAL ENERGY    /    LAST 90 s");
            c.line(20,743,580,743,grid);
            int last=0,y=0;double avg=0;int n=0;
            for(auto& pt:history){
                double age=s.clock-pt.clock;if(age>90)continue;
                int x=580-int(age*6.2),v=743-int(std::clamp(pt.te,-5.,5.)*13.);
                if(last)c.line(last,y,x,v,pt.te>0?mint:gold,5);
                if(age<=20){avg+=pt.te;n++;}
                last=x;y=v;
            }
            c.label(425,638,26,white,num(avg/std::max(n,1),"%+.1f")+" m/s");
        }else{
            metric(40,220,"ALL UP   kg",num(s.mass));
            metric(315,220,"WATER   kg",num(s.water),s.dump?gold:mint);
            metric(40,342,"RES   charge",s.temp?num(s.soc)+"%":"--");
            metric(315,342,"RES   est. temp",s.temp?num(s.temp)+"\xb0"+"C":"--",s.temp>=55?gold:white);
            metric(40,466,"BANK",num(s.bank,"%+.0f")+"\xb0");
            metric(315,466,"AGL   m",num(s.agl));
            c.label(300,580,23,dim,"TRAINING MODEL    /    SIM ONLY",true);
            c.box(16,645,568,164,tile);
            c.label(300,670,36,s.dump?gold:mint,s.dump?"STOP WATER DUMP":"DUMP WATER",true);
            c.label(300,734,25,dim,"Both wing tanks   /   "+num(s.water/2,"%.1f")+" kg each",true);
        }
        std::string status;
        if(GetTickCount64()<until)status=notice;
        else if(!nativeOnly){
            switch(panel::mirrorState.load()){
                case panel::MirrorState::minimized:status="Minimized - press XCSoar to restore";break;
                case panel::MirrorState::blocked:status="Check XCSoar window capture";break;
                case panel::MirrorState::opening:status="Waiting for XCSoar window";break;
                case panel::MirrorState::idle:status=autoPending?"Starting XCSoar":"Press XCSoar to open map";break;
                default:break;
            }
        }
        if(!status.empty()){c.box(0,776,600,48,ink);c.label(300,780,26,gold,status,true);}
        c.box(0,830,297,70,tile);c.box(302,830,298,70,RGB(9,95,84));
        c.label(149,845,30,white,systems?"FLIGHT":"SYSTEMS",true);
        c.label(450,845,30,white,"XCSoar",true);
    }
    GdiFlush();
    auto p=std::make_shared<panel::Pixels>();p->width=600;p->height=900;
    auto data=static_cast<unsigned char*>(c.pixels);
    p->bgra.assign(data,data+600*900*4);display=std::move(p);
}
inline XPLMCommandRef pageCmd,xcCmd,drainCmd,logCmd;
inline std::ofstream logbook;
inline double lastRecord=-1;
inline void stopRecord(){
    if(logbook.is_open())logbook.close();
    lastRecord=-1;
}
inline void record(){
    if(!logbook.is_open()||state.paused)return;
    if(state.clock<lastRecord){stopRecord();report("Saved previous flight");return;}
    if(lastRecord>=0 && state.clock-lastRecord<.9)return;
    logbook.precision(12);
    logbook<<state.clock<<','<<state.lat<<','<<state.lon<<','<<state.alt<<','<<state.ias<<','<<state.te<<','<<state.bank<<','<<state.mass<<','<<state.track<<','<<scalar("soaringlab/res/kw")<<std::endl;
    if(!logbook){stopRecord();report("Flight log write failed");return;}
    lastRecord=state.clock;
}
inline void toggleLog(){
    if(logbook.is_open()){stopRecord();report("Flight saved");return;}
    wchar_t root[32768];auto size=GetEnvironmentVariableW(L"LOCALAPPDATA",root,32768);
    if(!size||size>=32768)return;
    auto dir=fs::path(root)/L"SoaringLab"/L"Flights";
    fs::create_directories(dir);
    char name[96];SYSTEMTIME t{};GetLocalTime(&t);
    sprintf_s(name,"JS3-%04u%02u%02u-%02u%02u%02u-%03u.csv",t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,t.wMilliseconds);
    if(fs::exists(dir/name))return;
    logbook.clear();logbook.open(dir/name);
    if(!logbook){report("Flight log unavailable");return;}
    logbook<<"time,lat,lon,alt,ias,te,bank,mass,track,kw"<<std::endl;
    report("Recording in SoaringLab / Flights");
}
inline XPLMMenuID menu{};
inline int parentItem=-1;
inline int action(XPLMCommandRef cmd,XPLMCommandPhase phase,void*){
    if(phase!=xplm_CommandBegin)return 1;
    if(cmd==logCmd){
        try{toggleLog();}catch(...){stopRecord();report("Flight log unavailable");}
    }else if(cmd==pageCmd){
        autoPending=false;
        panel::Target active;
        if(nativeOnly||!active.find())systems=!systems;
        else systems=false;
        nativeOnly=true;
    }else if(cmd==drainCmd){
        if(nativeOnly&&systems&&state.on){
            auto d=XPLMFindCommand("soaringlab/water/toggle");if(d)XPLMCommandOnce(d);
        }
    }else if(cmd==xcCmd){
        openComputer(false);
    }
    return 0;
}
inline void menuClick(void*,void* command){XPLMCommandOnce(static_cast<XPLMCommandRef>(command));}
inline void controls(bool enable){
    if(enable){
        autoPending=true;poweredSince=0;until=0;state={};
        auto root=XPLMFindPluginsMenu();
        parentItem=XPLMAppendMenuItem(root,"JS3 flight computer",nullptr,1);
        menu=XPLMCreateMenu("JS3 flight computer",root,parentItem,menuClick,nullptr);
        pageCmd=XPLMCreateCommand("soaringlab/panel/page","JS3 flight / systems");
        xcCmd=XPLMCreateCommand("soaringlab/panel/xcsoar","JS3 open XCSoar");
        drainCmd=XPLMCreateCommand("soaringlab/panel/drain","JS3 systems page dump valve");
        logCmd=XPLMCreateCommand("soaringlab/panel/record","JS3 start or stop flight recording");
        XPLMAppendMenuItem(menu,"Start / stop flight recording",logCmd,1);
        XPLMAppendMenuItem(menu,"Flight / Systems",pageCmd,1);
        XPLMAppendMenuItem(menu,"Open XCSoar",xcCmd,1);
        for(auto cmd:{pageCmd,xcCmd,drainCmd,logCmd})XPLMRegisterCommandHandler(cmd,action,1,nullptr);
    }else{
        for(auto cmd:{pageCmd,xcCmd,drainCmd,logCmd})XPLMUnregisterCommandHandler(cmd,action,1,nullptr);
        XPLMDestroyMenu(menu);XPLMRemoveMenuItem(XPLMFindPluginsMenu(),parentItem);
        stopRecord();link.close();display.reset();history.clear();nativeOnly=systems=false;
    }
}
inline float update(float,float,int,void*){
    try{
        const bool ok=sample();
        // Wait for the user aircraft's position and avionics to settle. Do
        // this once per load, never respawn a client the pilot just closed.
        if(!ok||!state.on)poweredSince=0;
        else if(autoPending){
            const auto now=GetTickCount64();
            if(!poweredSince)poweredSince=now;
            if(now-poweredSince>=3000){
                char name[256]{},path[1024]{};
                XPLMGetNthAircraftModel(0,name,path);
                if(!_stricmp(name,"JS3.acf")||!_stricmp(name,"JS3_RES.acf"))
                    openComputer(true);
            }
        }
        if(ok){link.step();record();}
        recording=logbook.is_open();
        render(ok);
    }catch(...){display.reset();}
    return .2f;
}
}
