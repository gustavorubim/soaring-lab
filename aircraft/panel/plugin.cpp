#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include "capture.h"
#include <GL/gl.h>
#include <XPLMDataAccess.h>
#include <XPLMDisplay.h>
#include <XPLMGraphics.h>
#include <XPLMPlugin.h>
#include <XPLMUtilities.h>
#include "screen.h"

namespace {
panel::Feed feed;
std::jthread worker;
XPLMDataRef panelType = nullptr;
int texture = 0;
bool enabled = false;
std::shared_ptr<panel::Pixels> uploaded;

int draw(XPLMDrawingPhase, int, void*) {
    auto frame = feed.read();
    if (!frame || nav::nativeOnly || !nav::state.on)frame=nav::display;
    if (!frame)return 1;
    const int pass = XPLMGetDatai(panelType);
    // Calibrate the independent albedo and emissive passes of GLOBAL_cockpit_lit.
    const float light = pass == 1 ? 0.58f : pass == 2 ? 0.98f : 1.0f;
    XPLMSetGraphicsState(0,1,0,0,0,0,0);
    if (!texture) XPLMGenerateTextureNumbers(&texture,1);
    XPLMBindTexture2d(texture,0);
    if (frame != uploaded) {
        constexpr GLenum bgra = 0x80E1, clampToEdge = 0x812F;
        if (!uploaded || frame->width != uploaded->width || frame->height != uploaded->height) {
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,clampToEdge);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,clampToEdge);
            glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,frame->width,frame->height,0,bgra,
                         GL_UNSIGNED_BYTE,frame->bgra.data());
            XPLMDebugString(frame==nav::display?"SoaringPanel: native computer.\n":"SoaringPanel: XCSoar mirror.\n");
        } else {
            glTexSubImage2D(GL_TEXTURE_2D,0,0,0,frame->width,frame->height,bgra,
                            GL_UNSIGNED_BYTE,frame->bgra.data());
        }
        uploaded = frame;
    }
    // WGC supplies rows top first. The UVs of JS3_cockpit.obj cover the whole
    // panel. Its physical glass is 2:3 even though the backing image is square.
    glColor4f(light,light,light,1);
    glBegin(GL_QUADS);
    glTexCoord2f(0,0); glVertex2i(0,1024);
    glTexCoord2f(1,0); glVertex2i(1024,1024);
    glTexCoord2f(1,1); glVertex2i(1024,0);
    glTexCoord2f(0,1); glVertex2i(0,0);
    glEnd();
    glColor4f(1,1,1,1);
    return 1;
}

void stop() {
    if (!enabled) return;
    XPLMUnregisterDrawCallback(draw,xplm_Phase_Gauges,0,nullptr);
    XPLMUnregisterFlightLoopCallback(nav::update,nullptr);
    nav::controls(false);
    worker.request_stop();
    worker.join();
    feed.publish(nullptr);
    uploaded.reset();
    if (texture && wglGetCurrentContext()) {
        const GLuint ownTexture = GLuint(texture);
        glDeleteTextures(1,&ownTexture);
        texture = 0;
    }
    enabled = false;
}
} // namespace

PLUGIN_API int XPluginStart(char* name, char* signature, char* description) {
    strcpy_s(name,256,"SoaringPanel");
    strcpy_s(signature,256,"com.soaringlab.js3.xcsoar");
    strcpy_s(description,256,"Display the Soaring Lab XCSoar window on the JS3 flight computer.");
    panelType = XPLMFindDataRef("sim/graphics/view/panel_render_type");
    return panelType != nullptr;
}
PLUGIN_API int XPluginEnable() {
    if (enabled) return 1;
    if (!XPLMRegisterDrawCallback(draw,xplm_Phase_Gauges,0,nullptr)) return 0;
    try {
        worker = std::jthread(panel::capture,&feed);
        nav::controls(true);
        XPLMRegisterFlightLoopCallback(nav::update,-1,nullptr);
        enabled = true;
        XPLMDebugString("SoaringPanel: flight computer ready.\n");
        return 1;
    } catch (...) {
        XPLMUnregisterDrawCallback(draw,xplm_Phase_Gauges,0,nullptr);
        return 0;
    }
}
PLUGIN_API void XPluginDisable() { stop(); }
PLUGIN_API void XPluginStop() { stop(); }
PLUGIN_API void XPluginReceiveMessage(XPLMPluginID, int, void*) {}
