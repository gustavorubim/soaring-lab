#pragma once

// A single verified, non-minimized XCSoar window. No desktop / screen capture.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
// Avoid embedding the developer's absolute checkout path in the shipped DLL.
#define WINRT_NO_SOURCE_LOCATION
#include <windows.h>
#include <dwmapi.h>
#include <d3d11.h>
#include <windows.graphics.capture.interop.h>
#include <windows.graphics.directx.direct3d11.interop.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Graphics.Capture.h>
#include <winrt/Windows.Graphics.DirectX.Direct3D11.h>
#include <chrono>
#include <atomic>
#include <filesystem>
#include <fstream>
#include <memory>
#include <mutex>
#include <thread>
#include <vector>

namespace panel {
using namespace std::chrono_literals;
using namespace winrt::Windows::Graphics::Capture;
using namespace winrt::Windows::Graphics::DirectX;
using winrt::check_hresult;

struct Pixels {
    int width, height;
    std::vector<unsigned char> bgra;
};

struct Feed {
    std::mutex mutex;
    std::shared_ptr<Pixels> image;
    void publish(std::shared_ptr<Pixels> p) {
        std::lock_guard lock(mutex);
        image = std::move(p);
    }
    std::shared_ptr<Pixels> read() {
        std::lock_guard lock(mutex);
        // Windows stops producing new frames when the window is unchanged,
        // including a paused simulation. The worker clears on target loss.
        return image;
    }
};

inline std::atomic<DWORD> localPid{};
enum class MirrorState { idle, opening, minimized, live, blocked };
inline std::atomic<MirrorState> mirrorState{MirrorState::idle};
struct Target {
    DWORD pid{};
    HWND hwnd{};
    winrt::handle process;
    long long area{};

    static BOOL CALLBACK choose(HWND w, LPARAM value) noexcept {
        auto& self = *reinterpret_cast<Target*>(value);
        DWORD owner = 0;
        GetWindowThreadProcessId(w, &owner);
        if (owner != self.pid || !IsWindowVisible(w) ||
            GetWindow(w, GW_OWNER)) return TRUE;
        RECT r{};
        if (!GetClientRect(w, &r) || r.right < 120 || r.bottom < 180) return TRUE;
        long long area = 1LL * r.right * r.bottom;
        if (area > self.area) {
            self.hwnd = w;
            self.area = area;
        }
        return TRUE;
    }

    bool authorized() const {
        DWORD owner = 0;
        if (!hwnd || !process || !IsWindowVisible(hwnd) || IsIconic(hwnd) ||
            !GetWindowThreadProcessId(hwnd, &owner) || owner != pid ||
            WaitForSingleObject(process.get(),0) != WAIT_TIMEOUT) return false;
        return readPid() == pid;
    }

    static DWORD desktopPid() {
        wchar_t root[32768];
        auto n = GetEnvironmentVariableW(L"LOCALAPPDATA",root,32768);
        if (!n || n >= 32768) return 0;
        std::ifstream input(std::filesystem::path(root) / L"SoaringLab" / L"xcsoar.pid");
        DWORD id = 0;
        if (!(input >> id) || !id) return 0;
        input >> std::ws;
        return input.eof() ? id : 0;
    }

    static DWORD readPid() {
        // The app's managed client can start after the aircraft. Do not
        // let an old desktop pid file mask a still-running aircraft client.
        const DWORD desktop=desktopPid(), own=localPid.load();
        if(!desktop || !own)return desktop ? desktop : own;
        winrt::handle candidate(OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,desktop));
        wchar_t path[32768];DWORD len=32768;
        if(candidate && WaitForSingleObject(candidate.get(),0)==WAIT_TIMEOUT &&
           QueryFullProcessImageNameW(candidate.get(),0,path,&len) &&
           !_wcsicmp(std::filesystem::path(path).filename().c_str(),L"XCSoar.exe"))return desktop;
        return own;
    }

    bool locate() {
        hwnd=nullptr;area=0;
        pid = readPid();
        if (!pid) return false;
        process.attach(OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE,FALSE,pid));
        if (!process) return false;
        wchar_t file[32768];
        DWORD n = 32768;
        if (!QueryFullProcessImageNameW(process.get(),0,file,&n) ||
            _wcsicmp(std::filesystem::path(file).filename().c_str(),L"XCSoar.exe") != 0)
            return false;
        if(WaitForSingleObject(process.get(),0)!=WAIT_TIMEOUT)return false;
        EnumWindows(choose,reinterpret_cast<LPARAM>(this));
        return true; // also recognize a process starting up or minimized
    }
    bool minimized() const {return hwnd && IsIconic(hwnd);}
    bool find() {return locate() && authorized();}
    void restore() const {
        DWORD owner{};
        if(minimized() && GetWindowThreadProcessId(hwnd,&owner) && owner==pid &&
           WaitForSingleObject(process.get(),0)==WAIT_TIMEOUT)
            ShowWindowAsync(hwnd,SW_SHOWNOACTIVATE);
    }
};

class WindowStream {
    winrt::com_ptr<ID3D11Device> dev;
    winrt::com_ptr<ID3D11DeviceContext> ctx;
    winrt::com_ptr<ID3D11Texture2D> staging;
    GraphicsCaptureItem item{nullptr};
    Direct3D11CaptureFramePool pool{nullptr};
    GraphicsCaptureSession session{nullptr};
    const Target& target;
    D3D11_TEXTURE2D_DESC surface{};

public:
    explicit WindowStream(const Target& t) : target(t) {
        if (!GraphicsCaptureSession::IsSupported()) throw winrt::hresult_error(E_NOTIMPL);
        check_hresult(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,
            D3D11_CREATE_DEVICE_BGRA_SUPPORT,nullptr,0,D3D11_SDK_VERSION,
            dev.put(),nullptr,ctx.put()));
        winrt::com_ptr<IInspectable> raw;
        check_hresult(CreateDirect3D11DeviceFromDXGIDevice(dev.as<IDXGIDevice>().get(),raw.put()));
        auto interop = winrt::get_activation_factory<GraphicsCaptureItem,IGraphicsCaptureItemInterop>();
        if (!target.authorized()) throw winrt::hresult_error(E_ACCESSDENIED);
        check_hresult(interop->CreateForWindow(t.hwnd,winrt::guid_of<GraphicsCaptureItem>(),
            winrt::put_abi(item)));
        if (!target.authorized()) throw winrt::hresult_error(E_ACCESSDENIED);
        auto size = item.Size();
        if (size.Width>4096 || size.Height>4096) throw winrt::hresult_error(E_INVALIDARG);
        pool = Direct3D11CaptureFramePool::CreateFreeThreaded(
            raw.as<Direct3D11::IDirect3DDevice>(),DirectXPixelFormat::B8G8R8A8UIntNormalized,2,size);
        session = pool.CreateCaptureSession(item);
        session.StartCapture();
    }
    ~WindowStream() {
        try { session.Close(); } catch (...) {}
        try { pool.Close(); } catch (...) {}
    }

    std::shared_ptr<Pixels> next() {
        auto frame = pool.TryGetNextFrame();
        if (!frame) return {};
        using Access = ::Windows::Graphics::DirectX::Direct3D11::IDirect3DDxgiInterfaceAccess;
        winrt::com_ptr<ID3D11Texture2D> src;
        check_hresult(frame.Surface().as<Access>()->GetInterface(__uuidof(ID3D11Texture2D),src.put_void()));
        D3D11_TEXTURE2D_DESC d{};
        src->GetDesc(&d);
        const auto size = frame.ContentSize();
        if (size.Width != static_cast<int>(d.Width) || size.Height != static_cast<int>(d.Height))
            throw winrt::hresult_error(E_CHANGED_STATE); // Resize. Reopen with the new size.

        // WGC includes the non-client title bar. Crop using physical pixels.
        RECT client{}, outer{};
        POINT origin{};
        if (!GetClientRect(target.hwnd,&client) || !ClientToScreen(target.hwnd,&origin)
            || FAILED(DwmGetWindowAttribute(target.hwnd,DWMWA_EXTENDED_FRAME_BOUNDS,
                                            &outer,sizeof(outer)))) return {};
        const LONG left = origin.x-outer.left, top = origin.y-outer.top;
        if (left<0 || top<0 || left+client.right>size.Width || top+client.bottom>size.Height ||
            client.right<120 || client.bottom<180) return {};
        if (!staging || surface.Width!=UINT(client.right) || surface.Height!=UINT(client.bottom)) {
            surface = d;
            surface.Width = client.right;
            surface.Height = client.bottom;
            surface.BindFlags = 0;
            surface.MiscFlags = 0;
            surface.Usage = D3D11_USAGE_STAGING;
            surface.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
            staging = nullptr;
            check_hresult(dev->CreateTexture2D(&surface,nullptr,staging.put()));
        }
        D3D11_BOX region{UINT(left),UINT(top),0,UINT(left)+surface.Width,UINT(top)+surface.Height,1};
        ctx->CopySubresourceRegion(staging.get(),0,0,0,0,src.get(),0,&region);
        auto result = std::make_shared<Pixels>();
        result->width = client.right;
        result->height = client.bottom;
        size_t bytes = result->width*4ULL;
        result->bgra.resize(bytes*result->height);
        D3D11_MAPPED_SUBRESOURCE map{};
        check_hresult(ctx->Map(staging.get(),0,D3D11_MAP_READ,0,&map));
        for (int y=0; y<result->height; ++y)
            memcpy(result->bgra.data()+bytes*y,
                   static_cast<unsigned char*>(map.pData)+size_t(y)*map.RowPitch,bytes);
        ctx->Unmap(staging.get(),0);
        unsigned light = 0, dark = 0;
        for (size_t i=0;i+3<result->bgra.size();i+=4*173) {
            const int value = result->bgra[i]+result->bgra[i+1]+result->bgra[i+2];
            light += value>390;
            dark += value<320;
        }
        if (light<4 || dark<4) return {};
        return result;
    }
};

inline void capture(std::stop_token stop, Feed* feed) noexcept {
    try {
        winrt::init_apartment(winrt::apartment_type::multi_threaded);
        SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        while (!stop.stop_requested()) {
            try {
                Target target;
                if (!target.locate()) mirrorState=MirrorState::idle;
                else if(target.minimized()) mirrorState=MirrorState::minimized;
                else if(target.authorized()) {
                    mirrorState=MirrorState::opening;
                    WindowStream stream(target);
                    const auto started=GetTickCount64();
                    bool received=false;
                    while (!stop.stop_requested() && target.authorized()) {
                        auto pixels = stream.next();
                        if (pixels && target.authorized()) {
                            feed->publish(std::move(pixels));
                            received=true;
                            mirrorState=MirrorState::live;
                        }
                        if(!received && GetTickCount64()-started>5000){
                            mirrorState=MirrorState::blocked;
                            break;
                        }
                        std::this_thread::sleep_for(100ms);
                    }
                }else mirrorState=MirrorState::opening;
            } catch (...) { mirrorState=MirrorState::blocked; }
            feed->publish(nullptr);
            for (int i=0; i<10 && !stop.stop_requested(); ++i) std::this_thread::sleep_for(50ms);
        }
        winrt::uninit_apartment();
    } catch (...) { /* Offline panel remains available. */ }
}
} // namespace panel
