# Android APK ni qadoqlaydi (cook tayyor bo'lsa -SkipCook bilan tez). Natija: Saved\AndroidPhoneYorug
# Telefonda yorug'lik pishirilgan (AndroidEngine.ini: r.AllowStaticLighting=True), muharrirda esa False (Lumen):
# cooker muharrir qiymatini olib, statik yorug'liksiz shader cook qilardi -> telefonda "Failed to find shader map" bilan yiqilardi
param([switch]$SkipCook)
$loyiha = Split-Path $PSScriptRoot -Parent
$env:ANDROID_HOME = Join-Path $loyiha 'Saved\AndroidToolchain'
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
$env:NDKROOT = Join-Path $env:ANDROID_HOME 'ndk\27.2.12479018'
$env:NDK_ROOT = $env:NDKROOT
$env:JAVA_HOME = 'C:\Program Files\Android\openjdk\jdk-21.0.8'
# Gradle (Java 21) TEMP yo'li uzun bo'lsa 'Unable to establish loopback connection' bilan yiqiladi: qisqa papka
New-Item -ItemType Directory -Force 'C:\Tmp' | Out-Null
$env:TEMP = 'C:\Tmp'; $env:TMP = 'C:\Tmp'
$env:GRADLE_USER_HOME = Join-Path $env:ANDROID_HOME 'GradleCache'
$cook = if ($SkipCook) { '-skipcook' } else { '-cook' }
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun "-project=$loyiha\BozorUnreal.uproject" -platform=Android -cookflavor=ASTC -clientconfig=Development -build -skipbuildeditor $cook '-MapsToCook=/Game/UI/Maps/BoshMenyu+/Game/Bozor/Maps/Bozor+/Engine/EngineSky/SM_SkySphere+/Engine/EngineSky/M_Sky_Panning_Clouds2+/Engine/MapTemplates/Sky/DaylightAmbientCubemap+/Game/Bozor/Mobil/T_Osmon_PC+/Game/Bozor/Mobil/M_Mobil_Osmon' '-AdditionalCookerOptions=-ini:Engine:[/Script/Engine.RendererSettings]:r.AllowStaticLighting=True' -stage -pak -package -archive "-archivedirectory=$loyiha\Saved\AndroidPhoneYorug" -unattended -NoP4 -utf8output '-ubtargs=-NoHotReloadFromIDE -NoUBA' *> "$loyiha\Saved\Logs\Savdogar-YorugPackage.log"
Get-Content "$loyiha\Saved\Logs\Savdogar-YorugPackage.log" -Tail 3
