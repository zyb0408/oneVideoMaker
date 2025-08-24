#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键视频生成器主程序
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QDir
from src.gui.main_window import MainWindow
from src.utils.logger import setup_logger


def main():
    """主程序入口"""
    # 设置正确的工作目录（解决App包启动时路径问题）
    if getattr(sys, 'frozen', False):
        # 打包后的应用
        app_dir = Path(sys.executable).parent
        os.chdir(app_dir)
    
    # 设置应用程序信息
    app = QApplication(sys.argv)
    app.setApplicationName("一键视频生成器")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("OneWordVideoMaker")
    
    # 创建必要的目录
    create_directories()
    
    # 设置日志
    setup_logger()
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec())


def create_directories():
    """创建项目所需的目录结构"""
    directories = [
        "src/data/stories",
        "src/data/audio", 
        "src/data/videos",
        "logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    main()