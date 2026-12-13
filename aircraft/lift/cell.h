#pragma once
#include <algorithm>
#include <cmath>

struct Point {
    double x, y, z;
    bool valid() const { return std::isfinite(x) && std::isfinite(y) && std::isfinite(z); }
};

inline double separation(Point a,Point b) {
    return std::hypot(a.x-b.x,a.y-b.y,a.z-b.z);
}

inline Point ahead(Point here,double headingDeg) {
    const double t = headingDeg * 0.017453292519943295;
    return {here.x+800*std::sin(t),here.y,here.z-800*std::cos(t)};
}

inline double rate(Point position, Point center) {
    const auto x = (position.x-center.x)/100, z = (position.z-center.z)/100;
    const auto y = position.y-center.y;
    if (x*x+z*z >= 9 || y < -225 || y > 300) return 0;
    const double taper = std::clamp(std::min(y+225,300-y)/75,0.,1.);
    return 2.0 * taper * std::exp(-.5*(x*x+z*z));
}

// A power equivalent only. This cannot reproduce a vertical gust or ridge lift.
inline float forwardNewtons(Point plane, Point center, double kg, double airspeed) {
    if (!plane.valid() || !center.valid() || !(kg>100 && kg<1000 && airspeed>=18 && airspeed<65))
        return 0;
    return static_cast<float>(std::min(450.,kg*9.80665*rate(plane,center)/airspeed));
}
