#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速导入测试 - 验证所有核心模块是否可以正常导入
"""

import sys

def test_imports():
    """测试核心模块导入"""
    print("🔍 测试核心模块导入...")
    
    try:
        # 测试PySide6核心组件
        from PySide6.QtWidgets import QApplication, QWidget
        from PySide6.QtCore import Qt, Signal
        from PySide6.QtGui import QFont
        print("✅ PySide6核心组件")
        
        # 测试多媒体组件
        from PySide6.QtMultimedia import QMediaPlayer
        from PySide6.QtMultimediaWidgets import QVideoWidget
        print("✅ PySide6多媒体组件")
        
        # 测试核心业务模块
        from src.core.config_manager import config_manager
        print("✅ 配置管理器")
        
        from src.core.story_generator import StoryGenerator
        print("✅ 故事生成器")
        
        from src.core.tts_generator import TTSGenerator
        print("✅ TTS生成器")
        
        from src.core.video_composer import VideoComposer
        print("✅ 视频合成器")
        
        from src.core.history_manager import history_manager
        print("✅ 历史管理器")
        
        # 测试GUI模块
        from src.gui.main_window import MainWindow
        print("✅ 主窗口")
        
        print("\n🎉 所有模块导入成功！程序可以正常运行。")
        return True
        
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        return False

if __name__ == "__main__":
    if test_imports():
        print("\n✅ 测试通过，可以运行: uv run python main.py")
        sys.exit(0)
    else:
        print("\n❌ 测试失败，请检查依赖安装")
        sys.exit(1)