@echo off
chcp 65001 >nul

echo GitHub AI Repo Manager baslatiliyor...

:: Python kontrolü
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [HATA] Python bulunamadi!
    echo Python'u https://www.python.org/downloads/ adresinden indirin.
    echo Kurulum sirasinda "Add Python to PATH" secenegini isaretleyin.
    echo.
    pause
    exit /b 1
)

:: Gereksinimleri sessizce kur
echo Kutuphaneler kontrol ediliyor...
pip install customtkinter PyGithub requests -q --disable-pip-version-check 2>nul

:: Uygulamayı başlat
python "%~dp0github_info.py"

if %errorlevel% neq 0 (
    echo.
    echo [HATA] Uygulama baslatilirken sorun olustu.
    pause
)
