#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <XPLMSound.h>

// Original synthesized cockpit sounds. X-Plane owns routing and volume.
// Buffers stay alive for the lifetime of the aircraft plugin.
namespace cockpit {
constexpr int rate=24000;
constexpr double tau=6.283185307179586;
struct Voice {
    std::vector<int16_t> pcm;
    FMOD_CHANNEL* channel{};
    static void ended(void* p,FMOD_RESULT){static_cast<Voice*>(p)->channel=nullptr;}
    void stop(){if(channel)XPLMStopAudio(channel);channel=nullptr;}
    void play(float gain,bool loop){
        if(gain<=.001f){stop();return;}
        if(!loop)stop();
        if(!channel)channel=XPLMPlayPCMOnBus(pcm.data(),int(pcm.size()*sizeof(int16_t)),
            FMOD_SOUND_FORMAT_PCM16,rate,1,loop,xplm_AudioInterior,ended,this);
        if(channel)XPLMSetAudioVolume(channel,gain);
    }
    template<typename F> void generate(int count,F sample){
        pcm.resize(count);
        for(int i=0;i<count;i++)
            pcm[i]=int16_t(std::clamp(sample(double(i)/rate),-1.,1.)*28000);
    }
};
struct Sound {
    Voice click,latch,servo,motor,wind,rumble;
    int last=-1,flaps=-1,brakes=-1,gear=-1;
    float spin=0;
    void init(){
        uint32_t state=861;
        auto noise=[&]{state=1664525*state+1013904223;return (state>>8)/8388608.-1.;};
        click.generate(2500,[&](double t){
            return (.65*noise()+.35*std::sin(tau*1600*t))*std::exp(-t*230)+
               .45*std::sin(tau*670*t)*std::exp(-std::abs(t-.018)*190);
        });
        latch.generate(6000,[&](double t){
            return (.38*noise()+.60*std::sin(tau*216*t))*std::exp(-t*58)+
                .48*std::sin(tau*462*t)*std::exp(-std::abs(t-.052)*102);
        });
        servo.generate(rate,[](double t){
            double a=tau*385*t+.16*std::sin(tau*10*t);
            return (.32*std::sin(a)+.16*std::sin(2*a)+.07*std::sin(3*a)+
                .13*std::sin(tau*105*t))*(1+.1*std::sin(tau*19*t));
        });
        motor.generate(rate,[](double t){
            double a=tau*84*t+.08*std::sin(tau*7*t);
            return .44*std::sin(a)+.22*std::sin(2*a)+.12*std::sin(3*a)+
                .105*std::sin(a*9)+.045*std::sin(a*18)+.035*std::sin(a*19);
        });
        double low=0;
        rumble.generate(rate,[&](double t){
            low+=.028*(noise()-low);
            return (low+.09*std::sin(tau*32*t))*(1+.34*std::sin(tau*9*t));
        });
        double body=0,hiss=0;
        wind.generate(3*rate,[&](double t){
            const double x=noise();
            body+=.049*(x-body);hiss+=.48*(x-hiss);
            return (body+.14*hiss)*std::min(1.,std::min(t,3-t)*50);
        });
    }
    void reset(){
        for(auto v:{&click,&latch,&servo,&motor,&wind,&rumble})v->stop();
        last=flaps=brakes=gear=-1;
        spin=0;
    }
    void update(int status,float rpm,float speed,float flap,float brake,int wheel,float dt,float buffet){
        if(!std::isfinite(rpm+speed+flap+brake+dt)){reset();return;}
        int detent=int(std::round(flap*5)),lock=brake>.04f;
        if(last>=0){
            if((last==0)!=(status==0)||detent!=flaps)click.play(.29f,false);
            if((status==3||status==6||last==3||last==6)&&status!=last)latch.play(.24f,false);
            if(lock!=brakes||wheel!=gear)latch.play(.33f,false);
        }
        last=status;flaps=detent;brakes=lock;gear=wheel;
        servo.play(status==3||status==6?.115f:0.f,true);
        const float target=std::clamp(rpm/2520.f,0.f,1.65f);
        spin+=(target-spin)*std::clamp(dt*(target>spin?3.f:1.8f),0.f,1.f);
        motor.play(.18f*spin,true);
        if(motor.channel)XPLMSetAudioPitch(motor.channel,std::max(.25f,spin));
        rumble.play(.62f*buffet,true);
        wind.play(std::clamp((speed-12.f)*.0022f,0.f,.16f)*(1.f+std::clamp(brake,0.f,1.f)),true);
    }
};
}
