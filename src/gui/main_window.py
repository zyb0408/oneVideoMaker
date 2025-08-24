# -*- coding: utf-8 -*-
"""
主窗口 - 应用程序的主界面
"""

import os
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QTabWidget, QVBoxLayout, QWidget, 
    QMenuBar, QStatusBar, QMessageBox, QApplication
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction, QIcon

# from .story_tab import StoryTab  # 故事生成选项卡已隐藏
from .tts_tab import TTSTab
from .video_tab import VideoTab
from .config_tab import ConfigTab
from ..core.config_manager import config_manager
from ..utils.logger import LoggerMixin
from ..utils.async_worker import TaskManager


class MainWindow(QMainWindow, LoggerMixin):
    """主窗口类"""
    
    # 自定义信号
    status_message = Signal(str)
    
    def __init__(self):
        super().__init__()
        
        # 初始化任务管理器
        self.task_manager = TaskManager(self)
        
        # 初始化界面
        self.init_ui()
        
        # 连接信号
        self.status_message.connect(self.show_status_message)
        
        # 启动时加载配置
        self.load_app_settings()
        
        self.logger.info("主窗口初始化完成")
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("一键视频生成器 - OneWordVideoMaker")
        
        # 设置窗口图标（如果有的话）
        # self.setWindowIcon(QIcon("icon.png"))
        
        # 创建中央widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建布局
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 创建选项卡widget
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # 创建各个选项卡
        self.create_tabs()
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建状态栏
        self.create_status_bar()
        
        # 应用样式
        self.apply_styles()
    
    def create_tabs(self):
        """创建选项卡"""
        # 故事生成选项卡（已隐藏）
        # self.story_tab = StoryTab(self.task_manager, self)
        # self.tab_widget.addTab(self.story_tab, "📝 故事生成")
        
        # TTS生成选项卡
        self.tts_tab = TTSTab(self.task_manager, self)
        self.tab_widget.addTab(self.tts_tab, "🔊 语音生成")
        
        # 视频合成选项卡
        self.video_tab = VideoTab(self.task_manager, self)
        self.tab_widget.addTab(self.video_tab, "🎬 视频合成")
        
        # 配置选项卡
        self.config_tab = ConfigTab(self)
        self.tab_widget.addTab(self.config_tab, "⚙️ 配置")
        
        # 连接选项卡间的数据传递
        self.connect_tab_signals()
    
    def connect_tab_signals(self):
        """连接选项卡之间的信号"""
        # 故事生成完成后，可以传递到TTS选项卡（已隐藏）
        # self.story_tab.story_generated.connect(self.tts_tab.set_story_text)
        
        # TTS生成完成后，可以传递到视频选项卡
        self.tts_tab.audio_generated.connect(self.video_tab.set_audio_file)
        
        # 配置更新后，通知其他选项卡
        self.config_tab.config_updated.connect(self.on_config_updated)
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")
        
        # 新建项目
        new_action = QAction("新建项目(&N)", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self.new_project)
        file_menu.addAction(new_action)
        
        file_menu.addSeparator()
        
        # 导入配置
        import_config_action = QAction("导入配置(&I)", self)
        import_config_action.triggered.connect(self.import_config)
        file_menu.addAction(import_config_action)
        
        # 导出配置
        export_config_action = QAction("导出配置(&E)", self)
        export_config_action.triggered.connect(self.export_config)
        file_menu.addAction(export_config_action)
        
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu("工具(&T)")
        
        # 清理临时文件
        cleanup_action = QAction("清理临时文件(&C)", self)
        cleanup_action.triggered.connect(self.cleanup_temp_files)
        tools_menu.addAction(cleanup_action)
        
        # 查看日志
        view_logs_action = QAction("查看日志(&L)", self)
        view_logs_action.triggered.connect(self.view_logs)
        tools_menu.addAction(view_logs_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助(&H)")
        
        # 关于
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_status_bar(self):
        """创建状态栏"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 显示就绪状态
        self.status_bar.showMessage("就绪", 2000)
        
        # 添加永久widget显示任务数量
        self.task_count_label = self.status_bar.addPermanentWidget(
            QWidget()  # 占位符，稍后会更新
        )
        
        # 定时更新任务计数
        self.task_timer = QTimer()
        self.task_timer.timeout.connect(self.update_task_count)
        self.task_timer.start(1000)  # 每秒更新一次
    
    def apply_styles(self):
        """应用样式"""
        # 基础样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: white;
            }
            
            QTabWidget::tab-bar {
                alignment: left;
            }
            
            QTabBar::tab {
                background-color: #e1e1e1;
                border: 1px solid #c0c0c0;
                padding: 8px 16px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 1px solid white;
            }
            
            QTabBar::tab:hover {
                background-color: #f0f0f0;
            }
        """)
    
    def load_app_settings(self):
        """加载应用程序设置"""
        try:
            app_settings = config_manager.get_app_settings()
            
            # 设置窗口大小
            width = app_settings.get("window_width", 1200)
            height = app_settings.get("window_height", 800)
            self.resize(width, height)
            
            # 居中显示
            self.center_window()
            
        except Exception as e:
            self.logger.warning(f"加载应用设置失败: {e}")
    
    def center_window(self):
        """将窗口居中显示"""
        screen = QApplication.primaryScreen().geometry()
        window = self.frameGeometry()
        center_point = screen.center()
        window.moveCenter(center_point)
        self.move(window.topLeft())
    
    def show_status_message(self, message: str, timeout: int = 5000):
        """显示状态栏消息"""
        self.status_bar.showMessage(message, timeout)
    
    def update_task_count(self):
        """更新任务计数显示"""
        count = self.task_manager.get_active_task_count()
        if count > 0:
            message = f"运行中任务: {count}"
            # 这里可以创建一个标签来显示任务数量
        else:
            message = ""
        
        # 更新状态栏右侧的任务计数
        # 这里简化处理，实际可以创建专门的widget
    
    def new_project(self):
        """新建项目"""
        reply = QMessageBox.question(
            self, "新建项目",
            "这将清空当前的所有内容，是否继续？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 取消所有正在运行的任务
            self.task_manager.cancel_all_tasks()
            
            # 清空各个选项卡的内容
            # self.story_tab.clear_content()  # 故事生成选项卡已隐藏
            self.tts_tab.clear_content()
            self.video_tab.clear_content()
            
            self.show_status_message("新项目已创建")
    
    def import_config(self):
        """导入配置"""
        from PySide6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入配置文件", "", "YAML文件 (*.yaml *.yml)"
        )
        
        if file_path:
            try:
                if config_manager.import_config(file_path):
                    QMessageBox.information(self, "成功", "配置导入成功！")
                    self.config_tab.refresh_config()
                    self.show_status_message("配置已导入")
                else:
                    QMessageBox.warning(self, "错误", "配置导入失败！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入配置时发生错误：{e}")
    
    def export_config(self):
        """导出配置"""
        from PySide6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出配置文件", "config_backup.yaml", "YAML文件 (*.yaml)"
        )
        
        if file_path:
            try:
                if config_manager.export_config(file_path):
                    QMessageBox.information(self, "成功", "配置导出成功！")
                    self.show_status_message("配置已导出")
                else:
                    QMessageBox.warning(self, "错误", "配置导出失败！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出配置时发生错误：{e}")
    
    def cleanup_temp_files(self):
        """清理临时文件"""
        reply = QMessageBox.question(
            self, "清理临时文件",
            "这将删除所有临时文件，是否继续？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                temp_dir = Path("temp")
                if temp_dir.exists():
                    import shutil
                    shutil.rmtree(temp_dir)
                    temp_dir.mkdir(exist_ok=True)
                
                QMessageBox.information(self, "完成", "临时文件清理完成！")
                self.show_status_message("临时文件已清理")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"清理临时文件时发生错误：{e}")
    
    def view_logs(self):
        """查看日志"""
        try:
            logs_dir = Path("logs")
            if logs_dir.exists():
                # 在系统文件管理器中打开日志目录
                import subprocess
                import platform
                
                if platform.system() == "Windows":
                    subprocess.run(["explorer", str(logs_dir)])
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", str(logs_dir)])
                else:  # Linux
                    subprocess.run(["xdg-open", str(logs_dir)])
                    
                self.show_status_message("已打开日志目录")
            else:
                QMessageBox.information(self, "提示", "日志目录不存在")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"打开日志目录时发生错误：{e}")
    
    def show_about(self):
        """显示关于对话框"""
        about_text = """
        <h2>一键视频生成器</h2>
        <p><b>版本:</b> 1.0.0</p>
        <p><b>描述:</b> 使用AI技术一键生成故事视频</p>
        <p><b>功能:</b></p>
        <ul>
            <li>AI故事生成</li>
            <li>语音合成</li>
            <li>视频合成</li>
            <li>配置管理</li>
        </ul>
        <p><b>技术栈:</b> Python, PySide6, FFmpeg</p>
        """
        
        QMessageBox.about(self, "关于", about_text)
    
    def on_config_updated(self):
        """配置更新时的处理"""
        self.show_status_message("配置已更新")
        
        # 通知各个选项卡配置已更新
        # self.story_tab.on_config_updated()  # 故事生成选项卡已隐藏
        self.tts_tab.on_config_updated()
        self.video_tab.on_config_updated()
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        # 检查是否有正在运行的任务
        if self.task_manager.get_active_task_count() > 0:
            reply = QMessageBox.question(
                self, "确认退出",
                "还有任务在运行中，是否强制退出？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.No:
                event.ignore()
                return
        
        # 保存窗口设置
        self.save_app_settings()
        
        # 取消所有任务
        self.task_manager.cancel_all_tasks()
        
        # 保存配置
        config_manager.save_config()
        
        self.logger.info("应用程序退出")
        event.accept()
    
    def save_app_settings(self):
        """保存应用程序设置"""
        try:
            config_manager.set("app_settings.window_width", self.width())
            config_manager.set("app_settings.window_height", self.height())
            
        except Exception as e:
            self.logger.warning(f"保存应用设置失败: {e}")