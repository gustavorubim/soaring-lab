#include "mast.h"
#include <cassert>
int main() {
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
