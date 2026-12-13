@echo off
setlocal
pushd "%~dp0..\.."
if not defined XPSDK set "XPSDK=%CD%\.sandbox\xpsdk\SDK"
if not defined VSCMD_VER (
  for /f "usebackq tokens=*" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do call "%%i\VC\Auxiliary\Build\vcvars64.bat"
)
if not exist .sandbox\res mkdir .sandbox\res
if not exist aircraft\JS3\plugins\SoaringRES\win_x64 mkdir aircraft\JS3\plugins\SoaringRES\win_x64
set "CXX=cl /nologo /std:c++20 /EHsc /O2 /MT /W4 /permissive- /DUNICODE /D_UNICODE /Fo.sandbox\res\"
%CXX% aircraft\res\test.cpp /Fe.sandbox\res\test.exe && .sandbox\res\test.exe || exit /b 1
%CXX% /LD /DIBM=1 /DXPLM200 /DXPLM210 /DXPLM300 /DXPLM301 /DXPLM303 /DXPLM400 /I"%XPSDK%\CHeaders\XPLM" aircraft\res\res.cpp /link /OUT:aircraft\JS3\plugins\SoaringRES\win_x64\SoaringRES.xpl /IMPLIB:.sandbox\res\plugin.lib "%XPSDK%\Libraries\Win\XPLM_64.lib"
set "STATUS=%ERRORLEVEL%"
popd
exit /b %STATUS%
