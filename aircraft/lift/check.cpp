#include "cell.h"
#include <cassert>
#include <cstdio>

int main(){
    constexpr Point a{21,850,-9};
    const auto north = ahead(a,0);
    const auto east = ahead(a,90);
    assert(north.z==-809 && north.x==21 && east.x==821);
    assert(rate(a,north)==0 && rate(north,north)==2);
    assert(rate({21,625,-809},north)==0 && rate({21,1150,-809},north)==0);
    assert(std::abs(rate({121,850,-809},north)-1.213061319)<1.e-6);
    assert(forwardNewtons(a,north,400,30)==0);
    assert(forwardNewtons(a,a,400,17)==0);
    assert(forwardNewtons(a,a,400,66)==0);
    assert(forwardNewtons(a,a,600,18)==450);
    assert(forwardNewtons({NAN,0,0},a,400,30)==0);
    for (double speed : {25.,40.,50.})
        assert(std::abs(forwardNewtons(a,a,400,speed)*speed/(400*9.80665)-2)<1.e-6);
    puts("Practice cell and force bounds passed");
}
