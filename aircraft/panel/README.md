# SoaringPanel

The Windows aircraft reads X-Plane datarefs directly and renders the Flight and Systems pages on the central display. Use the lower left button or **Plugins → JS3 flight computer → Flight / Systems**. Start and stop a CSV with the recording menu item. Logs go to `%LOCALAPPDATA%\SoaringLab\Flights`. Leave the app closed or use Training to review a log later.

Once the JS3 has valid telemetry and three seconds of avionics power, the panel selects XCSoar automatically. It prefers the desktop app's managed window, reconnects a verified aircraft session or starts the bundled client from Avionics. If you close XCSoar or select a native page, the panel respects that choice until you press **XCSoar** or reload the aircraft. The lower right button restores a minimized window. Control the map from XCSoar itself and leave its window open behind X-Plane.

The aircraft sends GGA, RMC and LXWP0 over a loopback-only TCP socket to its standalone client. Its port and process identity are saved alongside the isolated AircraftData profile. Reconnection can take about 30 seconds after an aircraft reload. At Adelaide and Aosta, the aircraft uses available regional maps in AircraftData/maps or XCSoarData/maps. A custom map selection takes precedence. Device settings, glider polar and tasks remain independent.

The plugin is part of `JS3/plugins/SoaringPanel/win_x64/SoaringPanel.xpl`.
Keep it inside this aircraft. The aircraft's `JS3_cockpit.obj` maps a
1024 × 1024 panel texture to 120 × 180 mm glass. The plugin uses the
[X-Plane gauge drawing phase](https://developer.x-plane.com/article/plugin-guidance-for-opengl-drawing/)
to supply separate day and emissive passes. When the live mirror is unavailable, the native computer can display telemetry without a desktop process.

## Data flow

In desktop mode the Python engine writes a decimal PID to
`%LOCALAPPDATA%\SoaringLab\xcsoar.pid`. The capture worker checks the process
name, window owner and lifetime. It uses the Windows
[window capture API](https://learn.microsoft.com/en-us/windows/win32/api/windows.graphics.capture.interop/nf-windows-graphics-capture-interop-igraphicscaptureiteminterop-createforwindow)
for the selected XCSoar window alone and crops off the title bar. Windows may
highlight the shared window. No desktop fallback, keyboard hook, screen
recording, remote video transport or remote-control path is provided by this plugin.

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

For a standalone integration check on a configured Windows machine, run
`aircraft\panel\build.cmd integration`, then `.sandbox\panel\integration.exe`
from the repository root. This requires the local packaged Avionics directory,
an existing JS3 profile and the Adelaide map downloaded by Soaring Lab. The
test copies the profile and map under `.sandbox/panel`, starts its own client
with simulated positions, checks capture and restore, then reconnects the
same client after recreating the server. Close the test window if XCSoar
asks for exit confirmation.
