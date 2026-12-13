#include "capture.h"
#include <iostream>

int main() {
    panel::Feed feed;
    std::jthread worker(panel::capture,&feed);
    for(int i=0;i<80;++i) {
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
        if(auto frame=feed.read()) {
            std::cout << "Verified nonblank XCSoar client pixels "
                      << frame->width << " x " << frame->height << "\n";
            return 0;
        }
    }
    std::cerr << "No valid XCSoar client frame within eight seconds\n";
    return 1;
}
