@echo off
rem Telefon uchun Bozor xaritasining yorug'ligini Lightmass bilan pishiradi (Bozor_BuiltData).
rem Kompyuter Lumen'da qoladi: r.AllowStaticLighting faqat shu buyruq va Android (AndroidEngine.ini) uchun yoqiladi.
rem Sifat: birinchi argument (Preview / Medium / High / Production), standart Medium.
rem Oldin bir marta: mobil_lightmap_uv.py -Tuzat (lightmap UV) va mobil_bake_tayyorla.py.
call "%~dp0ue_top.bat" || exit /b 1
set "SIFAT=%~1"
if "%SIFAT%"=="" set "SIFAT=Medium"
attrib -R "%~dp0..\Content\Bozor\Maps\Bozor.umap" >nul 2>&1
attrib -R "%~dp0..\Content\Bozor\Maps\Bozor_BuiltData.uasset" >nul 2>&1
"%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0..\BozorUnreal.uproject" -run=ResavePackages -Map=Bozor -ProjectOnly -MapsOnly -BuildLighting -Quality=%SIFAT% -AllowCommandletRendering "-ini:Engine:[/Script/Engine.RendererSettings]:r.AllowStaticLighting=True" -unattended -nop4 -nosplash > "%~dp0..\Saved\Logs\Savdogar-MobilBake.log" 2>&1
echo Bake tugadi, kod %ERRORLEVEL% - Saved\Logs\Savdogar-MobilBake.log
