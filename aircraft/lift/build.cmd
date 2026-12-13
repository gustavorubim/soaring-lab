@echo off
setlocal
pushd "%~dp0..\.."
if not defined XPSDK set "XPSDK=%CD%\.sandbox\xpsdk\SDK"
if not defined VSCMD_VER (
  for /f "usebackq tokens=*" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do call "%%i\VC\Auxiliary\Build\vcvars64.bat"
)
if not exist .sandbox\lift mkdir .sandbox\lift
if not exist aircraft\JS3\plugins\SoaringLift\win_x64 mkdir aircraft\JS3\plugins\SoaringLift\win_x64
set "CXX=cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /permissive- /Fo.sandbox\lift\"
%CXX% aircraft\lift\check.cpp /Fe.sandbox\lift\check.exe || exit /b 1
.sandbox\lift\check.exe || exit /b 1
set "API=/DIBM=1 /DXPLM200 /DXPLM210 /DXPLM300 /DXPLM301 /DXPLM303 /DXPLM400"
%CXX% %API% /I"%XPSDK%\CHeaders\XPLM" aircraft\lift\simulation.cpp /Fe.sandbox\lift\simulation.exe || exit /b 1
.sandbox\lift\simulation.exe || exit /b 1
%CXX% /LD %API% /I"%XPSDK%\CHeaders\XPLM" aircraft\lift\plugin.cpp /link /OUT:aircraft\JS3\plugins\SoaringLift\win_x64\SoaringLift.xpl /IMPLIB:.sandbox\lift\plugin.lib "%XPSDK%\Libraries\Win\XPLM_64.lib"
set "STATUS=%ERRORLEVEL%"
popd
exit /b %STATUS%
