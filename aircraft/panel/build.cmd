@echo off
setlocal
pushd "%~dp0..\.."
if not defined XPSDK set "XPSDK=%CD%\.sandbox\xpsdk\SDK"
if not defined VSCMD_VER (
  for /f "usebackq tokens=*" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do call "%%i\VC\Auxiliary\Build\vcvars64.bat"
)
if not exist .sandbox\panel mkdir .sandbox\panel
if not exist aircraft\JS3\plugins\SoaringPanel\win_x64 mkdir aircraft\JS3\plugins\SoaringPanel\win_x64
set "CXX=cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /permissive- /DUNICODE /D_UNICODE /DNDEBUG /Fo.sandbox\panel\"
set "LIBS=d3d11.lib windowsapp.lib dwmapi.lib user32.lib"
if "%~1"=="mirror" (
  %CXX% aircraft\panel\mirror.cpp /Febuild\SoaringMirror.exe /link %LIBS%
) else if "%~1"=="probe" (
  %CXX% aircraft\panel\probe.cpp /Fe.sandbox\panel\probe.exe /link %LIBS%
) else if "%~1"=="integration" (
  %CXX% /DIBM=1 /DXPLM200 /DXPLM210 /DXPLM300 /DXPLM301 /DXPLM303 /DXPLM400 /I"%XPSDK%\CHeaders\XPLM" aircraft\panel\integration.cpp /Fe.sandbox\panel\integration.exe /link %LIBS% ws2_32.lib
) else (
  %CXX% /LD /DIBM=1 /DXPLM200 /DXPLM210 /DXPLM300 /DXPLM301 /DXPLM303 /DXPLM400 /I"%XPSDK%\CHeaders\XPLM" aircraft\panel\plugin.cpp /link /OUT:aircraft\JS3\plugins\SoaringPanel\win_x64\SoaringPanel.xpl /IMPLIB:.sandbox\panel\plugin.lib "%XPSDK%\Libraries\Win\XPLM_64.lib" %LIBS% opengl32.lib gdi32.lib ws2_32.lib
)
set "STATUS=%ERRORLEVEL%"
popd
exit /b %STATUS%
