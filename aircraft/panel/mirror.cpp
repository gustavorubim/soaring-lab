// On-demand, window-only XCSoar mirror. Parent pipe closure ends capture.
#include "capture.h"
#include <io.h>
#include <fcntl.h>
#include <cstdio>
int main() {
    _setmode(_fileno(stdout),_O_BINARY);
    panel::Feed feed;
    std::jthread worker(panel::capture,&feed);
    while(std::getchar()=='?') {
        auto frame=feed.read();
        if(frame && (frame->width>2048 || frame->height>2048))frame.reset();
        const int dims[]={frame?frame->width:0,frame?frame->height:0};
        if(std::fwrite(dims,sizeof dims,1,stdout)!=1)return 1;
        if(frame && std::fwrite(frame->bgra.data(),frame->bgra.size(),1,stdout)!=1)return 1;
        if(std::fflush(stdout)!=0)return 1;
    }
}
