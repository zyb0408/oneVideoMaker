#!/bin/bash

# OneWordVideoMaker Mac 打包脚本
# 使用 uv 虚拟环境和 PyInstaller

set -e

echo "🚀 开始 Mac 打包流程..."

# 检查 uv 是否安装
if ! command -v uv &> /dev/null; then
    echo "❌ 错误: uv 未安装，请先安装 uv"
    echo "安装命令: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "📦 创建虚拟环境..."
    uv venv
fi

echo "📦 激活虚拟环境并安装依赖..."
source .venv/bin/activate
uv pip install -r pyproject.toml

# 安装 PyInstaller
echo "📦 安装 PyInstaller..."
uv pip install pyinstaller

# 清理之前的构建
echo "🧹 清理之前的构建文件..."
rm -rf build/ dist/

# 检查必要文件
if [ ! -f "main.py" ]; then
    echo "❌ 错误: main.py 文件不存在"
    exit 1
fi

if [ ! -f "config.yaml" ]; then
    echo "⚠️  警告: config.yaml 文件不存在，将创建默认配置"
    touch config.yaml
fi

# 使用 PyInstaller 打包
echo "🔨 开始打包应用..."
pyinstaller build_mac.spec

# 检查打包结果
if [ -d "dist/OneWordVideoMaker.app" ]; then
    echo "✅ Mac 应用打包成功!"
    echo "📍 应用位置: dist/OneWordVideoMaker.app"
    
    # 确保配置文件被复制到正确位置
    echo "📋 复制配置文件..."
    if [ -f "config.yaml" ]; then
        cp config.yaml "dist/OneWordVideoMaker.app/Contents/MacOS/"
        cp config.yaml "dist/"
        echo "✅ config.yaml 已复制到应用包内和dist目录"
    else
        echo "⚠️  警告: config.yaml 文件不存在"
    fi
    
    # 创建启动脚本
    echo "📝 创建启动脚本..."
    cat > "dist/启动应用.sh" << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
./OneWordVideoMaker.app/Contents/MacOS/OneWordVideoMaker
EOF
    chmod +x "dist/启动应用.sh"
    echo "✅ 启动脚本已创建: dist/启动应用.sh"
    
    # 创建 DMG (可选)
    echo "📦 创建 DMG 安装包..."
    if command -v create-dmg &> /dev/null; then
        create-dmg \
            --volname "OneWordVideoMaker" \
            --window-pos 200 120 \
            --window-size 600 300 \
            --icon-size 100 \
            --icon "OneWordVideoMaker.app" 175 120 \
            --hide-extension "OneWordVideoMaker.app" \
            --app-drop-link 425 120 \
            "dist/OneWordVideoMaker.dmg" \
            "dist/"
        echo "✅ DMG 创建成功: dist/OneWordVideoMaker.dmg"
    else
        echo "ℹ️  提示: 安装 create-dmg 可生成 DMG 安装包"
        echo "安装命令: brew install create-dmg"
    fi
    
    echo ""
    echo "🎉 打包完成!"
    echo "📂 输出目录: dist/"
    echo "🚀 GUI模式: open dist/OneWordVideoMaker.app"
    echo "🐛 调试模式: dist/OneWordVideoMaker.app/Contents/MacOS/OneWordVideoMaker"
    echo ""
    echo "💡 如果应用无法启动，请在终端运行调试模式命令查看错误信息"
    
else
    echo "❌ 打包失败，请检查错误信息"
    exit 1
fi