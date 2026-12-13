#pragma once
#include <cmath>
#include <algorithm>

struct Mast {
    float deployment{}, angle{}, demand{}, idleTime{};
    bool master{}, extend{};
    float selfTest{}, status{};
    void toggleMaster() {
        if (deployment==0 && !extend) {
            master=!master;
            selfTest=master ? 1.8f : 0.f;
            status=master ? 1.f : 0.f;
        }
    }
    void toggleMast(float lever) {
        if(master && selfTest<=0 && lever<=.025f && (deployment==0 || deployment==1))
            extend=!extend;
    }
    // Brake and index before folding. Display codes match the generated LCD.
    void step(float dt, float lever, float shaftAngle) {
        dt = std::clamp(dt, 0.f, 0.2f);
        if (!master) { status=0; demand=0; return; }
        if (selfTest>0) { selfTest=std::max(0.f,selfTest-dt); status=1;return; }
        if (extend) {
            idleTime = 0;
            deployment = std::min(1.f, deployment + dt/6.f);
            status=3;
            if (deployment == 1) {
                demand = std::min({1.f, lever, demand + dt * .65f});
                status=demand>.025f?5.f:4.f;
                angle = demand>.025f?shaftAngle:0.f;
            }
        } else {
            demand = 0;
            status = deployment>0?6.f:lever>.025f?7.f:2.f;
            idleTime += dt;
            if (deployment == 1 && idleTime < 1.8f) angle = shaftAngle;
            else {
                float delta = std::remainder(angle,180.f);
                angle = delta - std::clamp(delta,-dt*95.f,dt*95.f);
                if (angle < 0) angle += 360.f;
                if (std::abs(std::remainder(angle,180.f)) < .001f) {
                    angle = 0;
                    deployment = std::max(0.f, deployment - dt/6.f);
                }
            }
        }
    }
};
