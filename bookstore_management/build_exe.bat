@echo off
chcp 65001 >nul
echo ===================================================
echo   DONG GOI HE THONG QUAN LY THU VIEN (.EXE)
echo ===================================================

cd /d "%~dp0"

if exist "..\.venv\Scripts\python.exe" (
    set PYTHON=..\.venv\Scripts\python.exe
) else (
    set PYTHON=python
)

echo [1/3] Cai dat thu vien can thiet...
"%PYTHON%" -m pip install -r requirements.txt

echo [2/3] Chay kiem thu nghiep vu truoc khi dong goi...
"%PYTHON%" tests\test_library_system.py
if errorlevel 1 (
    echo [LOI] Kiem thu that bai! Dung dong goi.
    pause
    exit /b 1
)

echo [3/3] Dang dong goi file QuanLyThuVien.exe...
"%PYTHON%" -m PyInstaller --clean --noconfirm build_exe.spec

if exist "dist\QuanLyThuVien.exe" (
    echo.
    echo [THANH CONG] File chay doc lap da duoc tao tai:
    echo   %CD%\dist\QuanLyThuVien.exe
) else (
    echo [LOI] Khong tim thay file exe sau khi build.
)
pause
