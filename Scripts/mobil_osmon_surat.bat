@echo off
rem Kompyuterdagi osmonni telefon uchun HDR cubemap'ga suratga oladi (Content/Bozor/Mobil). Xarita o'zgarmaydi.
rem Osmon yoki quyosh sozlamasi o'zgarsa qayta ishga tushiring.
call "%~dp0ue_top.bat" || exit /b 1
"%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0..\BozorUnreal.uproject" -run=pythonscript -script="%~dp0mobil_osmon_surat.py" -AllowCommandletRendering -unattended -nop4 -nosplash > "%~dp0..\Saved\Logs\Savdogar-MobilOsmon.log" 2>&1
echo Tugadi, kod %ERRORLEVEL% - Saved\Logs\Savdogar-MobilOsmon.log
