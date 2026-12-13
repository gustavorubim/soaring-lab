# SoaringPanel

SoaringPanel mirrors the live, app-launched XCSoar window onto the JS3 flight
computer. Run the Windows app and launch XCSoar from Soaring Lab. Leave
XCSoar open at its default portrait size. It can be behind X-Plane. Use
XCSoar's own window to change pages and settings. The cockpit display is
read-only.

The plugin is part of `JS3/plugins/SoaringPanel/win_x64/SoaringPanel.xpl`.
Keep it inside this aircraft. The aircraft's `JS3_cockpit.obj` maps a
1024 × 1024 panel texture to 120 × 180 mm glass. The plugin uses the
[X-Plane gauge drawing phase](https://developer.x-plane.com/article/plugin-guidance-for-opengl-drawing/)
to supply separate day and emissive passes. The bundled panel art remains
visible when there is no active feed.

## Data flow

The Python engine writes a decimal PID to
`%LOCALAPPDATA%\SoaringLab\xcsoar.pid`. The capture worker checks the process
name, window owner and lifetime. It uses the Windows
[window capture API](https://learn.microsoft.com/en-us/windows/win32/api/windows.graphics.capture.interop/nf-windows-graphics-capture-interop-igraphicscaptureiteminterop-createforwindow)
for the selected XCSoar window alone and crops off the title bar. Windows may
highlight the shared window. No desktop fallback, keyboard hook, screen
recording, network transport or remote-control path is provided by this plugin.

The worker samples at up to ten frames per second. The render callback
uploads new pixels only and never calls the Windows capture APIs. A missing PID,
closed or minimized window or denied capture permission clears
the live view. The last image stays visible while a paused window is unchanged.
The worker retries automatically. Use a current Windows 10 or
11 x64 system with hardware Direct3D 11 support. If the panel remains offline,
check that the managed XCSoar window is visible and inspect X-Plane's
`Log.txt` for `SoaringPanel`.

## Build and test on Windows

1. Install Visual Studio 2022 with Desktop development with C++ and a Windows
   SDK including C++/WinRT. Extract the official
   [X-Plane SDK 4.4.0-r2](https://github.com/X-Plane/xpsdk/releases/tag/xpsdk_4.4.0-r2).
   The SHA-256 of `XPSDK440-r2.zip` used for this build is
   `f27e8b5cd9d07d9c907709380fefe9f12b3d8a650855400bba7026ffbc3a4a74`.
2. Set `XPSDK` to the extracted SDK directory containing `CHeaders` and
   `Libraries`. The default is `.sandbox\xpsdk\SDK` under the repository.
3. From the repository root run `aircraft\panel\build.cmd` for the plugin and
   `aircraft\panel\build.cmd probe` for the stand-alone capture test.
4. Launch XCSoar from the app. Run `.sandbox\panel\probe.exe`. It checks for
   mixed light and dark pixels and prints the client dimensions. It writes no
   screenshots. Repeat with the window minimized to verify the no-frame case.
5. For simulator qualification, load this JS3 in X-Plane 12.4.4, compare the
   left/right orientation and labels against the desktop window, change a
   page, test at night, minimize and restore the window, then reload the
   aircraft. The capture test alone does not verify the X-Plane render pass.
