@echo off
rem Windows: cift tiklayinca araci baslatir. Turkce harf bilerek yok (eski kod sayfalarinda bozulur).
setlocal
cd /d "%~dp0"
title Instagram cevap otomasyonu
set "ADRES=http://127.0.0.1:8870"

set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 goto var
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 goto var
echo.
echo Python 3.9 ya da daha yenisi gerekli: https://www.python.org/downloads/
echo Kurulumda "Add python.exe to PATH" kutusunu isaretle, sonra bu dosyaya yeniden bas.
echo.
pause
exit /b 1

:var
if exist otodm.py goto dosya
echo otodm.py yok. Klasorun tamami inmemis olabilir.
pause
exit /b 1

:dosya
%PY% -c "import urllib.request as u; u.urlopen('%ADRES%/api/durum', timeout=2)" >nul 2>&1
if errorlevel 1 goto basla
echo Zaten calisiyor: %ADRES%
start "" "%ADRES%"
exit /b 0

:basla
echo Adres: %ADRES%
echo Bu pencere acik kaldikca calisir. Durdurmak icin Ctrl+C.
echo.
start "" /b %PY% -c "import time,webbrowser,urllib.request as u;exec('for i in range(40):\n try:\n  u.urlopen(\'%ADRES%/api/durum\',timeout=1);webbrowser.open(\'%ADRES%\');break\n except Exception:time.sleep(0.5)')"
%PY% otodm.py
if errorlevel 1 (
  echo.
  echo Durdu. Son satirlar nedenini yazar.
  pause
)
