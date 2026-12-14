#pragma once
#include <algorithm>
#include <cmath>
struct Airframe {
    float flex=0,velocity=0,water=0,draining=0,temperature=22,limit=1,buffet=0;
    void update(float dt,float g,float v,float alpha,float kw,float oat,bool ground){
        if(!std::isfinite(dt+g+v+alpha+kw+oat)||dt<=0)return;
        dt=std::min(dt,.2f);
        // Damped visual response to normal acceleration, relative to the
        // one-g shape. Leave X-Plane's aerodynamic flex model in charge.
        float target=ground?-.55f:std::clamp(g-1.f,-1.8f,3.4f);
        for(int i=0;i<10;++i){
            velocity+=(135.f*(target-flex)-9.f*velocity)*dt*.1f;
            flex+=velocity*dt*.1f;
        }
        buffet=ground?0.f:std::clamp((alpha-8.4f)/3.3f,0.f,1.f)*std::clamp(v/20.f,0.f,1.f);
        // Lumped simulator estimate. Cooling increases with forward speed.
        temperature+=dt*(.14f*std::pow(std::clamp(kw,0.f,55.f)/40.f,2.f)-
            (.0011f+.000033f*std::max(0.f,v))*(temperature-std::clamp(oat,-50.f,55.f)));
        limit=std::clamp((70.f-temperature)/15.f,0.f,1.f);
    }
    bool discharge(float* tanks,float dt){
        if(!std::isfinite(tanks[0]+tanks[1]+dt)||tanks[0]<0||tanks[1]<0){
            draining=0;return false;
        }
        water=tanks[0]+tanks[1];
        if(!draining||dt<=0)return false;
        // Equal flow while both valves are open. Close as a pair, including
        // on unexpected lateral imbalance, without ever increasing a station.
        if(std::abs(tanks[0]-tanks[1])>.05f){draining=0;return false;}
        float drained=std::min(dt,.2f)*.5f;
        for(int i=0;i<2;++i)tanks[i]=std::max(0.f,tanks[i]-drained);
        water=tanks[0]+tanks[1];
        if(water<=.001f)draining=0;
        return true;
    }
};
