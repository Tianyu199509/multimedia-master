@echo off
chcp 65001 > nul
echo ======================================
echo   音频合并 & 文件提取工具 - 打包脚本
echo ======================================
echo.

REM 检查Python环境
python --version > nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.10+
    pause
    exit /b 1
)

REM 检查是否安装了依赖
pip show PyQt6 > nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装依赖...
    pip install -r requirements.txt
)

pip show pyinstaller > nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装PyInstaller...
    pip install pyinstaller
)

REM 检查FFmpeg
if not exist "resources\ffmpeg.exe" (
    echo [警告] 未在 resources 目录找到 ffmpeg.exe
    echo [提示] 请下载FFmpeg并将 ffmpeg.exe 放入 resources 文件夹
    echo [提示] 下载地址: https://github.com/BtbN/FFmpeg-Builds/releases
    echo.
    set /p CONTINUE="是否继续打包（不含内嵌FFmpeg）? [y/N]: "
    if /i not "%CONTINUE%"=="y" (
        pause
        exit /b 1
    )
)

echo.
echo [步骤 1/2] 清理旧的构建文件...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

echo.
echo [步骤 2/2] 开始打包...
echo.

REM 打包命令
if exist "resources\ffmpeg.exe" (
    echo 使用内嵌FFmpeg模式打包...
    pyinstaller --onefile --windowed ^
        --name "AudioHebing" ^
        --add-data "resources;resources" ^
        --icon "resources\icon.ico" ^
        main.py
) else (
    echo 使用系统FFmpeg模式打包...
    pyinstaller --onefile --windowed ^
        --name "AudioHebing" ^
        main.py
)

if errorlevel 1 (
    echo.
    echo [错误] 打包失败!
    pause
    exit /b 1
)

echo.
echo ======================================
echo   打包完成!
echo   可执行文件位置: dist\AudioHebing.exe
echo ======================================
echo.

pause
