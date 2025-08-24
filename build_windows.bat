@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo 🚀 开始 Windows 打包流程...

REM 检查 uv 是否安装
where uv >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ 错误: uv 未安装，请先安装 uv
    echo 安装命令: powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist ".venv" (
    echo 📦 创建虚拟环境...
    uv venv
)

echo 📦 激活虚拟环境并安装依赖...
call .venv\Scripts\activate.bat
uv pip install -r pyproject.toml

REM 安装 PyInstaller
echo 📦 安装 PyInstaller...
uv pip install pyinstaller

REM 清理之前的构建
echo 🧹 清理之前的构建文件...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

REM 检查必要文件
if not exist "main.py" (
    echo ❌ 错误: main.py 文件不存在
    pause
    exit /b 1
)

if not exist "config.yaml" (
    echo ⚠️  警告: config.yaml 文件不存在，将创建默认配置
    type nul > config.yaml
)

REM 使用 PyInstaller 打包
echo 🔨 开始打包应用...
pyinstaller build_windows.spec

REM 检查打包结果
if exist "dist\OneWordVideoMaker" (
    echo ✅ Windows 应用打包成功!
    echo 📍 应用位置: dist\OneWordVideoMaker\
    
    REM 确保配置文件被复制到正确位置
    echo 📋 复制配置文件...
    if exist "config.yaml" (
        copy "config.yaml" "dist\OneWordVideoMaker\"
        echo ✅ config.yaml 已复制到应用目录
    ) else (
        echo ⚠️  警告: config.yaml 文件不存在
    )
    
    REM 创建启动脚本
    echo 📝 创建启动脚本...
    echo @echo off > "dist\OneWordVideoMaker\启动应用.bat"
    echo cd /d "%%~dp0" >> "dist\OneWordVideoMaker\启动应用.bat"
    echo OneWordVideoMaker.exe >> "dist\OneWordVideoMaker\启动应用.bat"
    
    REM 复制必要文件
    if exist "README.md" copy "README.md" "dist\OneWordVideoMaker\"
    
    echo.
    echo 🎉 打包完成!
    echo 📂 输出目录: dist\OneWordVideoMaker\
    echo 🚀 可以运行: dist\OneWordVideoMaker\OneWordVideoMaker.exe
    echo 📝 或双击: dist\OneWordVideoMaker\启动应用.bat
    
) else (
    echo ❌ 打包失败，请检查错误信息
    pause
    exit /b 1
)

echo.
echo 按任意键退出...
pause >nul