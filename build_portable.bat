@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul 2>&1

echo ========================================
echo    Video Processing Tool - Portable Build
echo    (Includes FFmpeg, no extra install needed)
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found, please install Python 3.10+
    pause
    exit /b 1
)

REM Check PyInstaller
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing PyInstaller...
    pip install pyinstaller
)

REM Clean old files
echo [1/5] Cleaning old build files...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

REM Build
echo [2/5] Building executable...
pyinstaller build.spec --noconfirm

if errorlevel 1 (
    echo [ERROR] Build failed!
    pause
    exit /b 1
)

REM Create portable directory
echo [3/5] Creating portable directory structure...
set PORTABLE_DIR=dist\VideoTool_Portable
mkdir "%PORTABLE_DIR%" 2>nul
move "dist\视频处理工具.exe" "%PORTABLE_DIR%\" >nul 2>&1

REM Create ffmpeg directory
mkdir "%PORTABLE_DIR%\ffmpeg" 2>nul

echo [4/5] Checking FFmpeg...
REM Check if system has ffmpeg
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo.
    echo [WARNING] FFmpeg not found in system PATH
    echo.
    echo Please manually download FFmpeg:
    echo   1. Visit https://www.gyan.dev/ffmpeg/builds/
    echo   2. Download ffmpeg-release-essentials.zip
    echo   3. Extract and copy ffmpeg.exe and ffprobe.exe
    echo      from bin folder to: %PORTABLE_DIR%\ffmpeg\
    echo.
) else (
    REM Copy system ffmpeg
    echo Copying FFmpeg...
    for /f "tokens=*" %%i in ('where ffmpeg') do (
        copy "%%i" "%PORTABLE_DIR%\ffmpeg\" >nul 2>&1
        goto :ffmpeg_done
    )
    :ffmpeg_done
    for /f "tokens=*" %%i in ('where ffprobe') do (
        copy "%%i" "%PORTABLE_DIR%\ffmpeg\" >nul 2>&1
        goto :ffprobe_done
    )
    :ffprobe_done
    echo FFmpeg copied successfully
)

REM Create launcher script
echo [5/5] Creating launcher script...
(
echo @echo off
echo cd /d "%%~dp0"
echo set PATH=%%~dp0ffmpeg;%%PATH%%
echo start "" "视频处理工具.exe"
) > "%PORTABLE_DIR%\Launch.bat"

REM Create readme
(
echo ========================================
echo    Video Processing Tool - Portable
echo ========================================
echo.
echo [How to Start]
echo   Double-click "Launch.bat" or "视频处理工具.exe"
echo.
echo [FFmpeg Setup]
echo   If the ffmpeg folder is empty:
echo   1. Visit https://www.gyan.dev/ffmpeg/builds/
echo   2. Download ffmpeg-release-essentials.zip
echo   3. Extract and copy files from bin folder to ffmpeg\
echo.
echo [Notes]
echo   - This folder can be moved anywhere
echo   - Do not delete files in ffmpeg folder
echo   - Settings are saved in user profile
echo.
echo ========================================
) > "%PORTABLE_DIR%\README.txt"

echo.
echo ========================================
echo Build Complete!
echo ========================================
echo.
echo Portable folder: %PORTABLE_DIR%
echo.
echo Structure:
echo   VideoTool_Portable\
echo   +-- 视频处理工具.exe    (Main program)
echo   +-- Launch.bat          (Launcher)
echo   +-- README.txt
echo   +-- ffmpeg\             (FFmpeg folder)
echo       +-- ffmpeg.exe
echo       +-- ffprobe.exe
echo.
echo Send the entire "VideoTool_Portable" folder to users
echo.
pause
