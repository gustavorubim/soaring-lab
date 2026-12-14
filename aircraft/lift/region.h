#pragma once
#include <array>
#include <cstdint>
#include <cmath>

// Version 1 of the regional field. Keep in sync with src/shared/region.ts.
// Offsets are metres east and north of the first published core.
namespace region {
struct Offset { double east,north; };
constexpr int pitch=2850;
inline bool generate(int x,int y,const std::array<Offset,7>& anchors,Offset& out) {
    uint32_t code=uint32_t(x)*0x9e3779b1u ^ uint32_t(y)*0x85ebca77u ^ 0x64d28c35u;
    code=(code^(code>>16))*0x7feb352du;
    code=(code^(code>>15))*0x846ca68bu;
    code^=code>>16;
    if ((code>>28)<3) return false;
    out={x*pitch+double(code%1801)-900,y*pitch+double((code>>12)%1801)-900};
    if (std::hypot(out.east,out.north)>160000) return false;
    for (auto p:anchors)
        if (std::hypot(out.east-p.east,out.north-p.north)<1100) return false;
    return true;
}
}
