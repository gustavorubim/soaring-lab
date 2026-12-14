#pragma once
#include "mast.h"

// One source owns the simulated motor command. The physical axis is never
// rewritten. A parked, non-idle USB lever cannot fight the panel encoder.
struct Selector {
    float dial=0,setting=0,position=0,switchUp=0;
    static float bounded(float n){
        return std::isfinite(n)?std::clamp(n,0.f,1.f):0.f;
    }
    float input(float axis) const {return dial?setting:bounded(axis);}
    static bool ready(const Mast& m){
        return m.master && m.selfTest<=0 && m.extend && m.deployment==1;
    }
    void source(const Mast& m,float axis){
        if(!m.master || m.selfTest>0 || m.demand>.025f || setting>.025f)return;
        if(dial && (!std::isfinite(axis)||axis>.025f))return;
        dial=dial?0.f:1.f;
        setting=0;
    }
    void turn(const Mast& m,float axis,int direction){
        if(!m.master || m.selfTest>0)return;
        if(!ready(m)){
            // Rolling back from SET IDLE arms panel control at zero.
            if(direction<0 && !m.extend && m.deployment==0){dial=1;setting=0;}
            return;
        }
        // Pick up the current requested power without a step to zero.
        const int tick=int(std::lround(input(axis)*20));
        setting=std::clamp(tick+direction,0,20)/20.f;
        dial=1;
    }
    void update(const Mast& m,float axis){
        if(!m.master){*this={};return;}
        if(!ready(m))setting=0;
        switchUp=m.extend?1.f:0.f;
        position=input(axis);
    }
};
