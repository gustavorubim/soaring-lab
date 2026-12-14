#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "region.h"

// Local coordinates are metres east/north. The planner uses the same integer
// hash and simulator-time phase in src/shared/sky.ts.
namespace sky {
struct Day {
    int peak=26, base=2700, period=900, gust=25, seed=41, wind=8, from=270, wave=0, terrain=100, front=0, cover=35;
};
constexpr double rad=.017453292519943295;
inline double smooth(double x) {
    x=std::clamp(x,0.,1.);
    return x*x*(3.-2.*x);
}
inline uint32_t hash(int x,int y,int seed) {
    auto h=uint32_t(x)*0x9e3779b1u ^ uint32_t(y)*0x85ebca77u ^ uint32_t(seed);
    h=(h^(h>>16))*0x7feb352du;
    h=(h^(h>>15))*0x846ca68bu;
    return h^(h>>16);
}
// Project the solar ray onto the sampled terrain normal. A ridge that
// occludes the ray reduces heating, water suppresses local triggering.
inline double exposure(double nx,double ny,double nz,bool wet,double azimuth,double elevation,bool shadow){
    if(wet)return .03;
    const double a=rad*azimuth,h=rad*elevation;
    const double direct=std::max(0.,(nx*std::sin(a)-nz*std::cos(a))*std::cos(h)+ny*std::sin(h));
    return (shadow?.25:1.)*std::clamp((.14+direct)/(.14+std::max(0.,std::sin(h))),.18,1.65);
}
// Wind-normal convergence zone moving inland from the initial anchor.
// Units are metres along wind, seconds, and equivalent vertical m/s.
inline double convergence(const Day& d,double e,double n,double t,double msl){
    if(!d.front)return 0;
    const double phase=rad*d.from;
    const double along=-e*std::sin(phase)-n*std::cos(phase);
    const double cross=e*std::cos(phase)-n*std::sin(phase);
    const double distance=along-std::min(4.,.145*d.wind)*t-210.*std::sin(cross/1500.+d.seed);
    const double width=430.+std::clamp(msl/d.base,0.,1.)*420.;
    const double r=distance/width;
    return .018*d.front*std::exp(-r*r)*smooth((d.base-msl)/320.);
}
inline double rotor(double wave,double agl,double time,double speed){
    const double r=smooth((1300-agl)/1000.)*smooth((speed-10)/6.);
    return r*std::min(1.6,std::abs(wave)*1.25)*(std::sin(1.3*time)+.45*std::sin(3.1*time));
}
struct Core {
    double e,n,width,peak,phase;
};
inline Core evolve(const Day& d,region::Offset p,double time,double msl) {
    const auto h=hash(int(std::round(p.east)),int(std::round(p.north)),d.seed);
    const double a=-std::sin(d.from*rad),b=-std::cos(d.from*rad);
    const double age=time/(d.period*(.8+.4*((h>>16)&255)/255.))+
        ((p.east==0&&p.north==0)?.38:(h&65535)/65536.);
    const double t=age-std::floor(age);
    const auto growth=smooth(t/.23)*smooth((.93-t)/.32);
    const auto level=std::clamp(msl/d.base,0.,1.);
    const auto speed=d.wind*.514444;
    const auto shift=std::min(1550.,speed*d.period*.25)*(t-.38)+
        std::min(600.,speed*55)*(level-.72);
    // Wind stretches thermals into bands. Daily variations of adjacent
    // cells overlap. Their contributions are summed before force limits.
    // Broad bands of similar yield run along the wind.
    const auto band=.5+.5*std::cos((p.east*b-p.north*a)/1450.+d.seed);
    const auto strength=(.80+.44*(h>>24)/255.)*(1.-std::min(.48,speed*.045)*band);
    const auto width=65.+70.*((h>>8)&255)/255.+35.*level;
    return {p.east+shift*a,p.north+shift*b,width,d.peak*.1*strength*growth*
        smooth((d.base-msl)/180.)*(.7+.3*std::sin(level*3.141592653589793)),t};
}
inline double sample(Core c,double e,double n) {
    const double r=std::hypot(e-c.e,n-c.n)/c.width;
    if(r>=4 || c.peak<=0)return 0;
    // Compensating annular downdraft. Both tails vanish at the edge.
    const auto q=(r-2.22)/.68;
    return c.peak*(std::exp(-.5*r*r)-.255*std::exp(-.5*q*q))*smooth(4-r);
}
// A bounded training approximation. Native slope lift stays with X-Plane.
// Sample a terrain cross-section upwind. A crest must fall away on both
// sides. Compute the phase from distance and smooth it over several frames.
template<class Ground>
inline double leeWave(double speed,double lapse,double height,Ground ground) {
    if(!(speed>=10 && speed<70 && lapse<8 && lapse>-20 && std::isfinite(height)))return 0;
    double z[27]{};
    for(int i=0;i<27;i++){
        z[i]=ground(i*500.);
        if(!std::isfinite(z[i]))return 0;
    }
    const double lambda=std::clamp(460.*speed/std::sqrt((9.8-lapse)/3.3),3800.,10500.);
    double strongest=0;
    for(int i=5;i<=21;i++){
        const double relief=z[i]-std::max(z[i-5],z[i+5]);
        if(relief<240 || z[i]<z[i-1] || z[i]<z[i+1])continue;
        const double distance=i*500.;
        const double gain=smooth((relief-240)/850.)*smooth((speed-10)/7.)*
            smooth((height-z[i]+450)/850.)*std::exp(-std::max(0.,height-z[i])/4600.);
        const double phase=6.283185307179586*(distance/lambda-.5);
        const double w=3.*gain*std::cos(phase)*std::exp(-distance/14500.);
        if(std::abs(w)>std::abs(strongest))strongest=w;
    }
    return strongest;
}
inline double heating(double elevation) {
    return std::isfinite(elevation)?smooth((elevation+1.)/40.):0.;
}
struct Air {
    double w=0,delta=0;
    void add(Core c,double e,double n,double dx,double dy,double time,int gust) {
        if(std::abs(c.e-e)>4*c.width+10 || std::abs(c.n-n)>4*c.width+10)return;
        auto left=sample(c,e-dx,n-dy),right=sample(c,e+dx,n+dy);
        auto phase=time*2.2+e*.033+n*.047;
        auto ripple=gust*.0012*c.peak*std::sin(phase)*std::cos(time*4.3+c.phase*53.);
        w+=(left+right)*.5+ripple;
        delta+=left-right+ripple*.20;
    }
    double moment(double kg) const {
        return std::clamp(kg*delta*2.4,-350.,350.);
    }
};
}
