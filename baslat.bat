@echo off
rem Acil Triyaj - Docker olmadan baslatma (Windows)
rem Kullanim: Dosya Gezgini'nde cift tiklayin.
rem Gereken tek sey: Python 3.11 veya ustu. Ilk calistirmada kurulum icin internet gerekir.
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Acil Triyaj
set "PYTHONUTF8=1"
set "ADRES=http://localhost:8000"

echo ==============================================
echo   Acil Triyaj - Docker olmadan başlatılıyor
echo ==============================================

rem 1) Python 3.11+ bul (once py baslaticisi, sonra python)
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1 && set "PY=py -3"
if not defined PY for %%V in (3.14 3.13 3.12 3.11) do (
    if not defined PY py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
)
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1 && set "PY=python"
if not defined PY (
    echo.
    echo HATA: Python 3.11 veya üstü bulunamadı.
    echo https://www.python.org/downloads/ adresinden kurun. Kurulumda
    echo "Add python.exe to PATH" kutusunu işaretleyin, sonra bu dosyayı yeniden çalıştırın.
    goto :hata
)
echo [1/4] Python bulundu: %PY%

rem 2) Sanal ortam ve bagimliliklar (yalnizca ilk calistirmada veya gereksinimler degisince)
set "VPY=%~dp0backend\.venv\Scripts\python.exe"
if not exist "%VPY%" (
    echo [2/4] Sanal ortam oluşturuluyor...
    %PY% -m venv "%~dp0backend\.venv" || goto :hata_venv
)
fc /b "backend\requirements.txt" "backend\.venv\kurulu-gereksinimler.txt" >nul 2>&1
if errorlevel 1 (
    echo [2/4] Bağımlılıklar kuruluyor, ilk seferde 1-2 dakika sürebilir...
    "%VPY%" -m pip install -q --disable-pip-version-check -r "backend\requirements.txt" || goto :hata_pip
    copy /y "backend\requirements.txt" "backend\.venv\kurulu-gereksinimler.txt" >nul
) else (
    echo [2/4] Bağımlılıklar zaten kurulu.
)

rem 3) Arayuz: ZIP'te hazir derlenmis gelir; yoksa ve Node varsa derlenir
if exist "frontend\dist\index.html" (
    echo [3/4] Arayüz hazır.
) else (
    where npm >nul 2>&1 || goto :hata_arayuz
    echo [3/4] Arayüz derleniyor...
    pushd frontend
    call npm ci --no-audit --no-fund && call npm run build
    popd
    if not exist "frontend\dist\index.html" goto :hata_arayuz
)

rem 4) Port kontrolu ve baslatma
netstat -ano -p tcp | findstr /r /c:":8000 .*LISTENING" >nul && goto :hata_port

echo [4/4] Uygulama başlatılıyor: %ADRES%
echo.
echo   Durdurmak için bu pencerede Ctrl+C'ye basın.
echo   Veriler backend\veri klasöründe saklanır.
echo   Not: Docker olmadan e-posta sunucusu (Mailpit) çalışmaz; uyarılar panoda
echo   görünür, e-postalar yönetici ekranında "Gönderilemedi" olarak listelenir.
echo.

if not defined TARAYICI_ACMA start "" /min powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 60;$i++){try{Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 '%ADRES%/api/saglik' | Out-Null; Start-Process '%ADRES%'; break}catch{Start-Sleep 1}}"

cd /d "%~dp0backend"
"%VPY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
echo.
echo Uygulama durduruldu.
pause
exit /b 0

:hata_venv
echo HATA: Sanal ortam oluşturulamadı.
goto :hata
:hata_pip
echo HATA: Bağımlılıklar kurulamadı. İnternet bağlantınızı kontrol edin.
goto :hata
:hata_arayuz
echo HATA: Derlenmiş arayüz (frontend\dist) bulunamadı ve derlenemedi (Node.js gerekli).
goto :hata
:hata_port
echo HATA: 8000 portu kullanımda. Docker sürümü açıksa önce durdurun:
echo     docker compose stop
goto :hata
:hata
echo.
pause
exit /b 1
