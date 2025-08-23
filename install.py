#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动安装脚本 - 安装项目所需的所有依赖
"""

import subprocess
import sys
import os


def install_dependencies():
    """安装依赖包"""
    print("🚀 开始安装一键视频生成器依赖包...")
    
    try:
        # 升级pip
        print("📦 升级pip...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # 安装requirements.txt中的依赖
        print("📦 安装项目依赖...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        
        print("✅ 依赖包安装完成！")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ 安装失败: {e}")
        return False


def check_ffmpeg():
    """检查FFmpeg是否已安装"""
    print("\n🔍 检查FFmpeg...")
    
    try:
        result = subprocess.run(["ffmpeg", "-version"], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ FFmpeg已安装")
            return True
        else:
            print("❌ FFmpeg未正确安装")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("❌ FFmpeg未安装")
        print("📋 安装说明:")
        print("  Windows: 下载FFmpeg并添加到PATH环境变量")
        print("  macOS: brew install ffmpeg")
        print("  Linux: sudo apt install ffmpeg")
        return False


def create_directories():
    """创建必要的目录"""
    print("\n📁 创建目录结构...")
    
    directories = [
        "src/data/stories",
        "src/data/audio", 
        "src/data/videos",
        "logs",
        "temp"
    ]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✅ 创建目录: {directory}")
        except Exception as e:
            print(f"❌ 创建目录失败 {directory}: {e}")
            return False
    
    return True


def main():
    """主函数"""
    print("🎬 一键视频生成器 - 环境配置")
    print("=" * 50)
    
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("❌ 需要Python 3.8或更高版本")
        return 1
    
    print(f"✅ Python版本: {sys.version}")
    
    # 安装依赖
    if not install_dependencies():
        return 1
    
    # 检查FFmpeg
    ffmpeg_ok = check_ffmpeg()
    
    # 创建目录
    if not create_directories():
        return 1
    
    print("\n" + "=" * 50)
    if ffmpeg_ok:
        print("🎉 环境配置完成！可以运行程序了。")
        print("🚀 运行命令: python main.py")
    else:
        print("⚠️ 环境基本配置完成，但需要手动安装FFmpeg")
        print("📋 请参考README.md中的FFmpeg安装说明")
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    input("\n按Enter键退出...")
    sys.exit(exit_code)