#include "mast.h"
#include "airframe.h"
#include <cassert>
int main() {
    Airframe air;
    float water[2]={79,79};
    air.draining=1;
    for(int i=0;i<100;i++)air.discharge(water,.1f);
    assert(std::abs(air.water-148)<.01f && water[0]==water[1]);
    for(int i=0;i<2100;i++)air.discharge(water,.1f);
    assert(air.water==0 && !air.draining);
    air.draining=1;water[1]=5;
    assert(!air.discharge(water,.1f) && !air.draining);
    for(int i=0;i<4200;i++)air.update(.1f,2,28,11,40,30,false);
    assert(air.limit<1 && air.buffet>.6f && std::abs(air.flex-1)<.01f);
    for(int i=0;i<5000;i++)air.update(.1f,1,35,1,0,15,false);
    assert(air.limit==1 && !air.buffet && std::abs(air.flex)<.01f);
    Mast m;
    m.step(.02f,1,0);
    assert(!m.master && !m.demand && !m.deployment);
    m.toggleMaster();
    m.toggleMast(0);
    assert(!m.extend);
    for(int i=0;i<100;++i)m.step(.02f,0,0);
    m.toggleMast(1);
    assert(!m.extend);
    m.toggleMast(0);
    for(int i=0;i<299;++i) { m.step(.02f,1,100); assert(m.demand==0 && m.angle==0); }
    for(int i=0;i<100;++i) m.step(.02f,1,114);
    assert(m.deployment==1 && m.demand==1 && m.angle==114);
    m.toggleMast(1);
    assert(m.extend);
    m.toggleMast(0);
    m.step(.02f,0,322);
    assert(m.demand==0 && m.deployment==1);
    for(int i=0;i<200;++i) m.step(.02f,0,315);
    assert(m.deployment<1 && m.angle==0);
    m.step(.02f,1,0);
    assert(m.demand==0);
    for(int i=0;i<500;++i) m.step(.02f,0,42);
    assert(m.deployment==0 && m.angle==0);
    m.toggleMaster();
    assert(!m.master);
}
