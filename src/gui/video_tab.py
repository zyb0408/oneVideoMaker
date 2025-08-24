# -*- coding: utf-8 -*-
"""
视频合成选项卡 - 处理视频合成功能
"""

import os
from datetime import datetime
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont, QColor, QPixmap, QPainter, QPen, QBrush, QImage

from PIL import Image, ImageDraw, ImageFont

from ..core.video_composer import VideoComposer, VideoCompositionRequest
from ..core.config_manager import config_manager
from ..utils.logger import LoggerMixin


class VideoTab(QWidget, LoggerMixin):
    """视频合成选项卡"""
    
    video_generated = Signal(str)  # 视频文件路径
    
    def __init__(self, task_manager, parent=None):
        super().__init__(parent)
        self.task_manager = task_manager
        self.video_composer = VideoComposer()
        self.current_thread = None
        
        self.current_video_path = ""
        self.current_audio_path = ""
        self.background_images = []
        self.story_text = ""
        self.background_color = "#000000"  # 默认背景颜色
        self.font_color = "#FFFFFF"  # 默认字体颜色
        self.animation_speed = 1.0  # 默认动画速度
        self.line_spacing = 20  # 默认行间距
        self.subtitle_area_top = 20  # 默认字幕区域顶部
        self.subtitle_area_bottom = 80  # 默认字幕区域底部
        
        self.init_ui()
        self.load_config()
        self.refresh_preset_images()  # 初始化时加载预设图片
        self._setup_preview_connections()  # 设置预览相关的信号连接
    
    def _setup_font_options(self):
        """根据系统设置字体选项"""
        import platform
        
        system = platform.system()
        
        if system == "Darwin":  # macOS
            font_options = [
                ("苹方字体 (PingFang)", "PingFang SC"),
                ("冬青黑体 (Hiragino Sans GB)", "Hiragino Sans GB"),
                ("华文黑体 (STHeiti)", "STHeiti Light"),
                ("Arial Unicode MS", "Arial Unicode MS"),
                ("系统默认字体", "System Default")
            ]
        elif system == "Windows":  # Windows
            font_options = [
                ("微软雅黑", "Microsoft YaHei"),
                ("黑体", "SimHei"),
                ("宋体", "SimSun"),
                ("楷体", "KaiTi"),
                ("Arial", "Arial"),
                ("系统默认字体", "System Default")
            ]
        else:  # Linux
            font_options = [
                ("文泉驿微米黑", "WenQuanYi Micro Hei"),
                ("文泉驿正黑", "WenQuanYi Zen Hei"),
                ("Noto Sans CJK", "Noto Sans CJK SC"),
                ("DejaVu Sans", "DejaVu Sans"),
                ("Liberation Sans", "Liberation Sans"),
                ("系统默认字体", "System Default")
            ]
        
        # 添加字体选项
        for display_name, font_name in font_options:
            self.font_combo.addItem(display_name, font_name)
        
        # 默认选择系统默认字体
        self.font_combo.setCurrentText("系统默认字体")
    
    def init_ui(self):
        """初始化用户界面"""
        layout = QHBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)
        
        # 左侧控制面板
        left_panel = self.create_control_panel()
        splitter.addWidget(left_panel)
        
        # 右侧预览面板
        right_panel = self.create_preview_panel()
        splitter.addWidget(right_panel)
        
        splitter.setSizes([450, 650])  # 调整分割比例，使界面更紧凑
    
    def create_control_panel(self):
        """创建控制面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 素材输入
        materials_group = QGroupBox("素材输入")
        materials_layout = QVBoxLayout(materials_group)
        materials_layout.setSpacing(6)  # 减小间距
        
        # 故事文本
        story_layout = QHBoxLayout()
        story_layout.addWidget(QLabel("故事文本:"))
        self.load_story_btn = QPushButton("📖 加载故事")
        self.load_story_btn.clicked.connect(self.load_story)
        story_layout.addWidget(self.load_story_btn)
        materials_layout.addLayout(story_layout)
        
        self.story_preview = QTextEdit()
        # 移除高度限制，让用户可以输入更多文字
        self.story_preview.setMinimumHeight(60)  # 设置最小高度
        self.story_preview.setPlaceholderText("故事文本预览...")
        materials_layout.addWidget(self.story_preview)
        
        # 音频文件
        audio_layout = QHBoxLayout()
        audio_layout.addWidget(QLabel("音频文件:"))
        self.load_audio_btn = QPushButton("🎵 选择音频")
        self.load_audio_btn.clicked.connect(self.load_audio)
        audio_layout.addWidget(self.load_audio_btn)
        materials_layout.addLayout(audio_layout)
        
        self.audio_info_label = QLabel("未选择音频文件")
        self.audio_info_label.setStyleSheet("font-size: 12px; color: #666;")  # 较小字体
        materials_layout.addWidget(self.audio_info_label)
        
        # 背景图片
        images_layout = QHBoxLayout()
        images_layout.addWidget(QLabel("背景图片:"))
        self.add_images_btn = QPushButton("🖼 添加图片")
        self.add_images_btn.clicked.connect(self.add_images)
        images_layout.addWidget(self.add_images_btn)
        materials_layout.addLayout(images_layout)
        
        # 预设图片选择
        preset_images_layout = QHBoxLayout()
        preset_images_layout.addWidget(QLabel("预设图片:"))
        self.preset_images_combo = QComboBox()
        self.preset_images_combo.addItem("请选择预设图片", "")
        preset_images_layout.addWidget(self.preset_images_combo)
        
        self.add_preset_btn = QPushButton("➕ 添加选中")
        self.add_preset_btn.clicked.connect(self.add_preset_image)
        preset_images_layout.addWidget(self.add_preset_btn)
        
        self.refresh_preset_btn = QPushButton("🔄 刷新")
        self.refresh_preset_btn.clicked.connect(self.refresh_preset_images)
        preset_images_layout.addWidget(self.refresh_preset_btn)
        materials_layout.addLayout(preset_images_layout)
        
        self.images_list = QListWidget()
        self.images_list.setMaximumHeight(60)  # 减小高度
        materials_layout.addWidget(self.images_list)
        
        layout.addWidget(materials_group)
        
        # 视频设置
        video_group = QGroupBox("视频设置")
        video_layout = QGridLayout(video_group)
        video_layout.setVerticalSpacing(6)  # 减小垂直间距
        
        video_layout.addWidget(QLabel("分辨率:"), 0, 0)
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(["1080p", "4K", "720p"])
        video_layout.addWidget(self.resolution_combo, 0, 1)
        
        video_layout.addWidget(QLabel("编码:"), 1, 0)
        self.codec_combo = QComboBox()
        self.codec_combo.addItems(["H.264", "H.265"])
        video_layout.addWidget(self.codec_combo, 1, 1)
        
        layout.addWidget(video_group)
        
        # 操作按钮
        buttons_layout = QVBoxLayout()
        buttons_layout.setSpacing(8)  # 减小按钮间距
        
        self.generate_btn = QPushButton("🎬 生成视频")
        self.generate_btn.setMinimumHeight(35)  # 减小按钮高度
        self.generate_btn.clicked.connect(self.generate_video)
        buttons_layout.addWidget(self.generate_btn)
        
        self.stop_btn = QPushButton("⏹ 停止生成")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_generation)
        buttons_layout.addWidget(self.stop_btn)
        
        self.save_btn = QPushButton("💾 保存视频")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.save_video)
        buttons_layout.addWidget(self.save_btn)
        
        layout.addLayout(buttons_layout)
        layout.addStretch()
        
        return panel
    
    def create_preview_panel(self):
        """创建预览面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(8)  # 减小间距
        
        # 文字样式
        text_group = QGroupBox("文字样式")
        text_layout = QGridLayout(text_group)
        text_layout.setVerticalSpacing(6)  # 减小垂直间距
        
        text_layout.addWidget(QLabel("字体:"), 0, 0)
        self.font_combo = QComboBox()
        # 根据系统自动设置字体选项
        self._setup_font_options()
        text_layout.addWidget(self.font_combo, 0, 1)
        
        text_layout.addWidget(QLabel("字号:"), 1, 0)
        self.font_size_spinbox = QSpinBox()
        self.font_size_spinbox.setRange(16, 120)
        self.font_size_spinbox.setValue(60)
        text_layout.addWidget(self.font_size_spinbox, 1, 1)
        
        text_layout.addWidget(QLabel("位置:"), 2, 0)
        self.position_combo = QComboBox()
        self.position_combo.addItems(["top", "center", "bottom"])
        self.position_combo.setCurrentText("bottom")
        text_layout.addWidget(self.position_combo, 2, 1)
        
        # 字体颜色设置
        text_layout.addWidget(QLabel("字体颜色:"), 3, 0)
        font_color_layout = QHBoxLayout()
        self.font_color_btn = QPushButton("#FFFFFF")
        self.font_color_btn.setMaximumWidth(80)
        self.font_color_btn.setStyleSheet("background-color: #FFFFFF; color: black;")
        self.font_color_btn.clicked.connect(self.choose_font_color)
        font_color_layout.addWidget(self.font_color_btn)
        font_color_layout.addStretch()
        text_layout.addLayout(font_color_layout, 3, 1)
        
        # 文字背景设置
        text_layout.addWidget(QLabel("背景颜色:"), 4, 0)
        background_layout = QHBoxLayout()
        self.background_color_btn = QPushButton("#000000")
        self.background_color_btn.setMaximumWidth(80)
        self.background_color_btn.setStyleSheet("background-color: #000000; color: white;")
        self.background_color_btn.clicked.connect(self.choose_background_color)
        background_layout.addWidget(self.background_color_btn)
        
        self.background_enabled_cb = QCheckBox("启用背景")
        self.background_enabled_cb.setChecked(True)
        background_layout.addWidget(self.background_enabled_cb)
        background_layout.addStretch()
        text_layout.addLayout(background_layout, 4, 1)
        
        text_layout.addWidget(QLabel("背景透明度:"), 5, 0)
        opacity_layout = QHBoxLayout()
        self.background_opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.background_opacity_slider.setRange(0, 100)
        self.background_opacity_slider.setValue(50)
        self.background_opacity_slider.valueChanged.connect(self.on_opacity_changed)
        opacity_layout.addWidget(self.background_opacity_slider)
        
        self.opacity_label = QLabel("50%")
        self.opacity_label.setMinimumWidth(40)
        opacity_layout.addWidget(self.opacity_label)
        text_layout.addLayout(opacity_layout, 5, 1)
        
        # 动画效果设置
        text_layout.addWidget(QLabel("动画效果:"), 6, 0)
        self.animation_combo = QComboBox()
        self.animation_combo.addItem("无动画", "none")
        self.animation_combo.addItem("淡入", "fade_in")
        self.animation_combo.addItem("打字机效果", "typewriter")
        self.animation_combo.addItem("滚动字幕", "scroll")
        self.animation_combo.addItem("从底部滑入", "slide_up")
        self.animation_combo.addItem("缩放效果", "scale")
        self.animation_combo.addItem("闪烁效果", "blink")
        self.animation_combo.setCurrentText("淡入")  # 默认选择
        text_layout.addWidget(self.animation_combo, 6, 1)
        
        # 动画速度设置（仅对打字机效果有效）
        text_layout.addWidget(QLabel("动画速度:"), 7, 0)
        speed_layout = QHBoxLayout()
        self.animation_speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.animation_speed_slider.setRange(1, 10)  # 1-10倍速度
        self.animation_speed_slider.setValue(5)  # 默认1倍速度
        self.animation_speed_slider.valueChanged.connect(self.on_animation_speed_changed)
        speed_layout.addWidget(self.animation_speed_slider)
        
        self.speed_label = QLabel("1.0x")
        self.speed_label.setMinimumWidth(40)
        speed_layout.addWidget(self.speed_label)
        text_layout.addLayout(speed_layout, 7, 1)
        
        # 行间距设置
        text_layout.addWidget(QLabel("行间距:"), 8, 0)
        line_spacing_layout = QHBoxLayout()
        self.line_spacing_spinbox = QSpinBox()
        self.line_spacing_spinbox.setRange(0, 50)  # 0-50像素行间距
        self.line_spacing_spinbox.setValue(20)  # 默认20像素
        self.line_spacing_spinbox.setSuffix("px")
        self.line_spacing_spinbox.setToolTip("设置文字行之间的间距，特别适用于滚动字幕")
        self.line_spacing_spinbox.valueChanged.connect(self.on_line_spacing_changed)
        line_spacing_layout.addWidget(self.line_spacing_spinbox)
        line_spacing_layout.addStretch()
        text_layout.addLayout(line_spacing_layout, 8, 1)
        
        # 字幕区域设置（仅适用于滚动字幕）
        text_layout.addWidget(QLabel("字幕区域:"), 9, 0)
        subtitle_area_layout = QVBoxLayout()
        
        # 顶部位置
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("顶部:"))
        self.subtitle_area_top_spinbox = QSpinBox()
        self.subtitle_area_top_spinbox.setRange(0, 80)  # 0-80%
        self.subtitle_area_top_spinbox.setValue(20)  # 默认20%
        self.subtitle_area_top_spinbox.setSuffix("%")
        self.subtitle_area_top_spinbox.setToolTip("设置字幕区域顶部位置（距离视频顶部的百分比）")
        self.subtitle_area_top_spinbox.valueChanged.connect(self.on_subtitle_area_changed)
        top_layout.addWidget(self.subtitle_area_top_spinbox)
        top_layout.addStretch()
        subtitle_area_layout.addLayout(top_layout)
        
        # 底部位置
        bottom_layout = QHBoxLayout()
        bottom_layout.addWidget(QLabel("底部:"))
        self.subtitle_area_bottom_spinbox = QSpinBox()
        self.subtitle_area_bottom_spinbox.setRange(20, 100)  # 20-100%
        self.subtitle_area_bottom_spinbox.setValue(80)  # 默认80%
        self.subtitle_area_bottom_spinbox.setSuffix("%")
        self.subtitle_area_bottom_spinbox.setToolTip("设置字幕区域底部位置（距离视频顶部的百分比）")
        self.subtitle_area_bottom_spinbox.valueChanged.connect(self.on_subtitle_area_changed)
        bottom_layout.addWidget(self.subtitle_area_bottom_spinbox)
        bottom_layout.addStretch()
        subtitle_area_layout.addLayout(bottom_layout)
        
        text_layout.addLayout(subtitle_area_layout, 9, 1)
        
        layout.addWidget(text_group)
        
        # 实时预览
        preview_group = QGroupBox("实时预览")
        preview_layout = QVBoxLayout(preview_group)
        preview_layout.setSpacing(6)  # 减小间距
        
        # 创建预览标签，用于显示预览图片
        self.preview_label = QLabel()
        self.preview_label.setMinimumSize(350, 250)  # 减小最小尺寸
        self.preview_label.setMaximumSize(700, 500)  # 减小最大尺寸
        self.preview_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setScaledContents(True)
        self.preview_label.setText("🎨 实时预览\n请添加文本和背景图片")
        preview_layout.addWidget(self.preview_label)
        
        # 预览控制按钮
        preview_control_layout = QHBoxLayout()
        preview_control_layout.setSpacing(8)  # 减小间距
        
        self.update_preview_btn = QPushButton("🔄 刷新预览")
        self.update_preview_btn.clicked.connect(self.update_preview)
        preview_control_layout.addWidget(self.update_preview_btn)
        
        self.auto_preview_cb = QCheckBox("实时更新")
        self.auto_preview_cb.setChecked(True)
        self.auto_preview_cb.stateChanged.connect(self.on_auto_preview_changed)
        preview_control_layout.addWidget(self.auto_preview_cb)
        
        preview_control_layout.addStretch()
        preview_layout.addLayout(preview_control_layout)
        
        layout.addWidget(preview_group)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold; padding: 4px;")
        layout.addWidget(self.status_label)
        
        return panel
    
    def load_config(self):
        """加载配置"""
        try:
            video_settings = config_manager.get_video_settings()
            self.resolution_combo.setCurrentText(video_settings.get("resolution", "1080p"))
            self.codec_combo.setCurrentText(video_settings.get("codec", "H.264"))
            
            text_style = config_manager.get_text_style()
            # 根据配置中的字体设置对应的选项
            font_family = text_style.get("font_family", "System Default")
            
            # 尝试在下拉框中找到对应的字体
            for i in range(self.font_combo.count()):
                if self.font_combo.itemData(i) == font_family:
                    self.font_combo.setCurrentIndex(i)
                    break
            else:
                # 如果找不到，使用默认字体
                for i in range(self.font_combo.count()):
                    if self.font_combo.itemData(i) == "System Default":
                        self.font_combo.setCurrentIndex(i)
                        break
            
            self.font_size_spinbox.setValue(text_style.get("font_size", 32))
            self.position_combo.setCurrentText(text_style.get("position", "bottom"))
            
            # 加载字体颜色设置
            font_color = text_style.get("font_color", "#FFFFFF")
            self.font_color = font_color
            self.font_color_btn.setText(font_color)
            self.font_color_btn.setStyleSheet(f"background-color: {font_color}; color: black;")
            
            # 加载背景颜色设置
            bg_color = text_style.get("background_color", "#000000")
            if bg_color.startswith('#') and len(bg_color) == 9:  # 如果包含透明度
                bg_color = bg_color[:7]  # 只取RGB部分
            self.background_color = bg_color
            self.background_color_btn.setText(bg_color)
            self.background_color_btn.setStyleSheet(f"background-color: {bg_color}; color: white;")
            
            self.background_enabled_cb.setChecked(text_style.get("background_enabled", True))
            opacity = int(text_style.get("background_opacity", 0.5) * 100)
            self.background_opacity_slider.setValue(opacity)
            self.opacity_label.setText(f"{opacity}%")
            
            # 加载动画设置
            animation = text_style.get("animation", "fade_in")
            for i in range(self.animation_combo.count()):
                if self.animation_combo.itemData(i) == animation:
                    self.animation_combo.setCurrentIndex(i)
                    break
            
            # 加载行间距设置
            line_spacing = text_style.get("line_spacing", 20)
            self.line_spacing = line_spacing
            if hasattr(self, 'line_spacing_spinbox'):
                self.line_spacing_spinbox.setValue(line_spacing)
            
        except Exception as e:
            self.logger.error(f"加载配置失败: {e}")
    
    def load_story(self):
        """加载故事"""
        # 获取默认故事目录
        stories_dir = Path(config_manager.get("file_paths.stories_dir", "data/stories"))
        stories_dir.mkdir(parents=True, exist_ok=True)
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择故事文件", 
            str(stories_dir), 
            "文本文件 (*.txt)"
        )
        if file_path:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            separator = "# ========================================\n\n"
            if separator in content:
                content = content.split(separator, 1)[1]
            
            preview = content[:100] + "..." if len(content) > 100 else content
            self.story_preview.setPlainText(preview)
            self.story_text = content
            self.status_label.setText(f"已加载故事: {os.path.basename(file_path)}")
            
            # 触发预览更新
            if hasattr(self, 'auto_preview_cb') and self.auto_preview_cb.isChecked():
                self.update_preview()
    
    def load_audio(self):
        """加载音频"""
        # 获取默认音频目录
        audio_dir = Path(config_manager.get("file_paths.audio_dir", "data/audio"))
        audio_dir.mkdir(parents=True, exist_ok=True)
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择音频文件", 
            str(audio_dir), 
            "音频文件 (*.mp3 *.wav)"
        )
        if file_path:
            self.current_audio_path = file_path
            self.audio_info_label.setText(f"文件: {os.path.basename(file_path)}")
            self.status_label.setText(f"已加载音频: {os.path.basename(file_path)}")
    
    def add_images(self):
        """添加图片"""
        # 获取默认图片目录
        images_dir = Path(config_manager.get("file_paths.images_dir", "data/images"))
        images_dir.mkdir(parents=True, exist_ok=True)
        
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择背景图片", 
            str(images_dir), 
            "图片文件 (*.png *.jpg *.jpeg)"
        )
        if file_paths:
            self.background_images.extend(file_paths)
            self.update_images_list()
            self.status_label.setText(f"已添加 {len(file_paths)} 张图片")
    
    def generate_video(self):
        """生成视频"""
        try:
            if not self.validate_input():
                return
            
            # 获取文本框中的实际内容
            story_content = self.story_preview.toPlainText().strip()
            
            request = VideoCompositionRequest(
                story_text=story_content,
                audio_path=self.current_audio_path,
                background_images=self.background_images,
                resolution=self.resolution_combo.currentText(),
                codec=self.codec_combo.currentText(),
                font_family=self.font_combo.currentData() or "System Default",
                font_size=self.font_size_spinbox.value(),
                font_color=self.font_color,
                text_position=self.position_combo.currentText(),
                background_color=self.background_color,
                background_opacity=self.background_opacity_slider.value() / 100.0,
                background_enabled=self.background_enabled_cb.isChecked(),
                line_spacing=self.line_spacing,  # 新增行间距参数
                subtitle_area_top=self.subtitle_area_top,  # 新增字幕区域顶部
                subtitle_area_bottom=self.subtitle_area_bottom,  # 新增字幕区域底部
                animation=self.animation_combo.currentData() or "fade_in",
                animation_duration=1.0,  # 可以后续增加控制
                animation_speed=self.animation_speed  # 动画速度倍数
            )
            
            self.set_generating_state(True)
            self.status_label.setText("正在生成视频...")
            self.status_label.setStyleSheet("color: blue; font-weight: bold;")
            
            self.current_thread = self.task_manager.run_video_composition(
                self.video_composer, request,
                progress_callback=self.on_progress_updated,
                finished_callback=self.on_generation_finished,
                error_callback=self.on_generation_error
            )
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"启动视频生成失败: {e}")
            self.set_generating_state(False)
    
    def validate_input(self):
        """验证输入"""
        # 检查文本框中的实际内容，而不是是否加载了文件
        story_content = self.story_preview.toPlainText().strip()
        if not story_content:
            QMessageBox.warning(self, "警告", "请在故事文本框中输入或加载故事内容")
            return False
        if not self.current_audio_path:
            QMessageBox.warning(self, "警告", "请选择音频文件")
            return False
        if not self.background_images:
            QMessageBox.warning(self, "警告", "请添加背景图片")
            return False
        return True
    
    def on_generation_finished(self, result):
        """生成完成"""
        self.set_generating_state(False)
        if result.success:
            self.current_video_path = result.video_path
            self.status_label.setText(f"生成完成！时长: {result.duration:.2f}秒")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            self.save_btn.setEnabled(True)  # 只启用保存按钮
            self.video_generated.emit(result.video_path)
        else:
            self.status_label.setText(f"生成失败: {result.error_message}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            QMessageBox.critical(self, "生成失败", f"视频生成失败：\n{result.error_message}")
    
    def on_progress_updated(self, progress):
        """进度更新"""
        self.progress_bar.setValue(progress)
    
    def on_generation_error(self, error_message):
        """生成错误"""
        self.set_generating_state(False)
        self.status_label.setText(f"错误: {error_message}")
        self.status_label.setStyleSheet("color: red; font-weight: bold;")
        QMessageBox.critical(self, "错误", f"视频生成出错：\n{error_message}")
    
    def stop_generation(self):
        """停止生成"""
        if self.current_thread:
            self.current_thread.stop()
            self.current_thread = None
        self.set_generating_state(False)
        self.status_label.setText("已停止生成")
    
    def set_generating_state(self, generating):
        """设置生成状态"""
        self.generate_btn.setEnabled(not generating)
        self.stop_btn.setEnabled(generating)
        self.progress_bar.setVisible(generating)
        if generating:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
    
    def save_video(self):
        """保存视频"""
        if not self.current_video_path:
            return
        
        # 获取默认视频目录
        videos_dir = Path(config_manager.get("file_paths.videos_dir", "data/videos"))
        videos_dir.mkdir(parents=True, exist_ok=True)
        
        default_name = f"视频_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
        default_path = str(videos_dir / default_name)
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存视频", 
            default_path, 
            "视频文件 (*.mp4)"
        )
        if file_path:
            import shutil
            shutil.copy2(self.current_video_path, file_path)
            QMessageBox.information(self, "成功", "视频已保存成功！")
            self.video_generated.emit(file_path)
    
    def clear_content(self):
        """清空内容"""
        self.story_preview.clear()
        self.story_text = ""
        self.current_audio_path = ""
        self.current_video_path = ""
        self.background_images.clear()
        self.images_list.clear()
        self.audio_info_label.setText("未选择音频文件")
        self.save_btn.setEnabled(False)
        self.status_label.setText("就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
    
    def on_config_updated(self):
        """配置更新"""
        self.load_config()
    
    def choose_font_color(self):
        """选择字体颜色"""
        from PySide6.QtWidgets import QColorDialog
        
        color = QColorDialog.getColor(QColor(self.font_color), self, "选择字体颜色")
        if color.isValid():
            self.font_color = color.name()
            self.font_color_btn.setText(self.font_color)
            # 根据颜色亮度调整按钮文字颜色
            text_color = "white" if self._is_dark_color(self.font_color) else "black"
            self.font_color_btn.setStyleSheet(f"background-color: {self.font_color}; color: {text_color};")
            
            # 触发预览更新
            self._on_content_changed()
    
    def choose_background_color(self):
        """选择背景颜色"""
        from PySide6.QtWidgets import QColorDialog
        
        color = QColorDialog.getColor(QColor(self.background_color), self, "选择背景颜色")
        if color.isValid():
            self.background_color = color.name()
            self.background_color_btn.setText(self.background_color)
            self.background_color_btn.setStyleSheet(f"background-color: {self.background_color}; color: white;")
            
            # 触发预览更新
            self._on_content_changed()
    
    def on_opacity_changed(self, value):
        """透明度滑块变化"""
        self.opacity_label.setText(f"{value}%")
    
    def on_animation_speed_changed(self, value):
        """动画速度滑块变化"""
        # 将滑块值（1-10）转换为速度倍数（0.2x-2.0x）
        speed = value / 5.0  # 1->0.2, 2->0.4, ..., 5->1.0, ..., 10->2.0
        self.animation_speed = speed
        self.speed_label.setText(f"{speed:.1f}x")
        
        # 触发预览更新
        self._on_content_changed()
    
    def on_line_spacing_changed(self, value):
        """行间距变化"""
        self.line_spacing = value
        
        # 触发预览更新
        self._on_content_changed()
    
    def on_subtitle_area_changed(self):
        """字幕区域变化"""
        self.subtitle_area_top = self.subtitle_area_top_spinbox.value()
        self.subtitle_area_bottom = self.subtitle_area_bottom_spinbox.value()
        
        # 确保底部大于顶部
        if self.subtitle_area_bottom <= self.subtitle_area_top:
            self.subtitle_area_bottom = self.subtitle_area_top + 20
            self.subtitle_area_bottom_spinbox.setValue(self.subtitle_area_bottom)
        
        # 触发预览更新
        self._on_content_changed()
    
    def refresh_preset_images(self):
        """刷新预设图片列表"""
        try:
            # 获取images目录
            images_dir = Path(config_manager.get("file_paths.images_dir", "data/images"))
            images_dir.mkdir(parents=True, exist_ok=True)
            
            # 清空下拉框（保留第一个选项）
            self.preset_images_combo.clear()
            self.preset_images_combo.addItem("请选择预设图片", "")
            
            # 支持的图片格式
            image_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff']
            
            # 扫描目录中的图片文件
            image_files = []
            for ext in image_extensions:
                image_files.extend(images_dir.glob(f'*{ext}'))
                image_files.extend(images_dir.glob(f'*{ext.upper()}'))
            
            # 按文件名排序
            image_files.sort(key=lambda x: x.name.lower())
            
            # 添加到下拉框
            for img_file in image_files:
                display_name = img_file.name
                # 如果文件名太长，截取前面部分
                if len(display_name) > 30:
                    display_name = display_name[:27] + "..."
                
                self.preset_images_combo.addItem(display_name, str(img_file))
            
            self.logger.info(f"已加载 {len(image_files)} 张预设图片")
            
            if len(image_files) == 0:
                self.preset_images_combo.addItem("（没有找到图片文件）", "")
                
        except Exception as e:
            self.logger.error(f"刷新预设图片失败: {e}")
            self.preset_images_combo.clear()
            self.preset_images_combo.addItem("加载失败", "")
    
    def add_preset_image(self):
        """添加选中的预设图片"""
        try:
            selected_image = self.preset_images_combo.currentData()
            if not selected_image or selected_image == "":
                QMessageBox.warning(self, "警告", "请先选择一张预设图片")
                return
            
            # 检查文件是否存在
            if not os.path.exists(selected_image):
                QMessageBox.warning(self, "警告", "选中的图片文件不存在")
                return
            
            # 检查是否已经添加过
            if selected_image in self.background_images:
                QMessageBox.information(self, "提示", "该图片已经在列表中")
                return
            
            # 添加到背景图片列表
            self.background_images.append(selected_image)
            
            # 更新显示列表
            self.update_images_list()
            
            self.status_label.setText(f"已添加预设图片: {os.path.basename(selected_image)}")
            
        except Exception as e:
            self.logger.error(f"添加预设图片失败: {e}")
            QMessageBox.critical(self, "错误", f"添加图片失败: {e}")
    
    def update_images_list(self):
        """更新图片列表显示"""
        self.images_list.clear()
        for img_path in self.background_images:
            self.images_list.addItem(os.path.basename(img_path))
        
        # 如果启用了实时预览，更新预览
        if hasattr(self, 'auto_preview_cb') and self.auto_preview_cb.isChecked():
            self.update_preview()
    
    def _setup_preview_connections(self):
        """设置预览相关的信号连接"""
        # 文本框内容变化时更新预览
        self.story_preview.textChanged.connect(self._on_content_changed)
        
        # 文字样式变化时更新预览
        self.font_combo.currentIndexChanged.connect(self._on_content_changed)  # 修复：使用currentIndexChanged
        self.font_size_spinbox.valueChanged.connect(self._on_content_changed)
        self.position_combo.currentTextChanged.connect(self._on_content_changed)
        self.animation_combo.currentTextChanged.connect(self._on_content_changed)  # 新增动画选择
        self.line_spacing_spinbox.valueChanged.connect(self._on_content_changed)  # 新增行间距变化
        self.subtitle_area_top_spinbox.valueChanged.connect(self._on_content_changed)  # 新增字幕区域变化
        self.subtitle_area_bottom_spinbox.valueChanged.connect(self._on_content_changed)  # 新增字幕区域变化
        
        # 字体颜色变化时更新预览
        self.font_color_btn.clicked.connect(self._on_content_changed)
        
        # 背景样式变化时更新预览
        self.background_enabled_cb.stateChanged.connect(self._on_content_changed)
        self.background_opacity_slider.valueChanged.connect(self._on_content_changed)
    
    def _on_content_changed(self):
        """内容变化时的处理"""
        if hasattr(self, 'auto_preview_cb') and self.auto_preview_cb.isChecked():
            # 使用定时器延迟更新，避免频繁更新
            if hasattr(self, '_preview_timer'):
                self._preview_timer.stop()
            else:
                self._preview_timer = QTimer()
                self._preview_timer.setSingleShot(True)
                self._preview_timer.timeout.connect(self.update_preview)
            
            self._preview_timer.start(500)  # 500ms延迟
    
    def on_auto_preview_changed(self, state):
        """实时预览开关变化"""
        if state == Qt.CheckState.Checked:
            self.update_preview()
    
    def update_preview(self):
        """更新预览图片"""
        try:
            # 检查是否有必要的内容
            story_content = self.story_preview.toPlainText().strip()
            if not story_content or not self.background_images:
                self.preview_label.setText("🎨 实时预览\n请添加文本和背景图片")
                return
            
            # 使用第一张背景图片进行预览
            background_path = self.background_images[0]
            if not os.path.exists(background_path):
                self.preview_label.setText("⚠️ 背景图片不存在")
                return
            
            # 生成预览图片
            preview_image = self._create_preview_image(background_path, story_content)
            if preview_image:
                # 转换为QPixmap并显示
                pixmap = self._pil_to_qpixmap(preview_image)
                self.preview_label.setPixmap(pixmap)
            else:
                self.preview_label.setText("⚠️ 预览生成失败")
                
        except Exception as e:
            self.logger.error(f"更新预览失败: {e}")
            self.preview_label.setText(f"⚠️ 预览错误: {str(e)[:30]}...")
    
    def _create_preview_image(self, background_path: str, text: str):
        """创建预览图片"""
        try:
            # 打开背景图片
            with Image.open(background_path) as bg_img:
                bg_img = bg_img.copy()
                
                # 缩放到合适的尺寸进行预览（比如800x600）
                preview_size = (800, 600)
                bg_img = bg_img.resize(preview_size, Image.Resampling.LANCZOS)
                
                # 获取文字样式设置
                font_size = int(self.font_size_spinbox.value() * 0.7)  # 适当缩小字号
                text_position = self.position_combo.currentText()
                background_enabled = self.background_enabled_cb.isChecked()
                background_opacity = self.background_opacity_slider.value() / 100.0
                
                # 添加文字
                img_with_text = self._add_text_to_preview_image(
                    bg_img, text, font_size, text_position, 
                    background_enabled, self.background_color, background_opacity
                )
                
                return img_with_text
                
        except Exception as e:
            self.logger.error(f"创建预览图片失败: {e}")
            return None
    
    def _add_text_to_preview_image(
        self, img: Image.Image, text: str, font_size: int, 
        position: str, bg_enabled: bool, bg_color: str, bg_opacity: float
    ) -> Image.Image:
        """在预览图片上添加文字"""
        if not text.strip():
            return img
        
        draw = ImageDraw.Draw(img)
        
        # 获取字体（简化版，使用系统默认字体）
        try:
            # 尝试加载中文字体
            font = self._get_preview_font(font_size)
        except Exception:
            font = ImageFont.load_default()
        
        # 只显示文本的前100个字符作为预览
        preview_text = text[:100] + "..." if len(text) > 100 else text
        
        # 计算文字位置
        img_width, img_height = img.size
        text_bbox = draw.textbbox((0, 0), preview_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        # 根据位置设置计算坐标
        if position == "top":
            x = (img_width - text_width) // 2
            y = 20
        elif position == "center":
            x = (img_width - text_width) // 2
            y = (img_height - text_height) // 2
        else:  # bottom
            x = (img_width - text_width) // 2
            y = img_height - text_height - 20
        
        # 绘制文字背景
        if bg_enabled and bg_color:
            padding = 10
            bg_color_rgb = self._hex_to_rgb(bg_color)
            if bg_color_rgb:
                alpha = int(255 * bg_opacity)
                # 创建半透明背景
                overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
                overlay_draw = ImageDraw.Draw(overlay)
                overlay_draw.rectangle(
                    [x - padding, y - padding, x + text_width + padding, y + text_height + padding],
                    fill=(*bg_color_rgb, alpha)
                )
                img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
                draw = ImageDraw.Draw(img)
        
        # 绘制文字（使用用户选择的字体颜色）
        font_color_rgb = self._hex_to_rgb(self.font_color)
        draw.text((x, y), preview_text, font=font, fill=font_color_rgb)
        
        return img
    
    def _get_preview_font(self, font_size: int):
        """获取预览用字体"""
        import platform
        system = platform.system()
        
        if system == "Darwin":  # macOS
            font_paths = [
                "/System/Library/Fonts/PingFang.ttc",
                "/System/Library/Fonts/Hiragino Sans GB.ttc",
                "/System/Library/Fonts/STHeiti Light.ttc"
            ]
        elif system == "Windows":
            font_paths = [
                "C:/Windows/Fonts/msyh.ttc",
                "C:/Windows/Fonts/simhei.ttf",
                "C:/Windows/Fonts/arial.ttf"
            ]
        else:  # Linux
            font_paths = [
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            ]
        
        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    return ImageFont.truetype(font_path, font_size)
                except Exception:
                    continue
        
        return ImageFont.load_default()
    
    def _hex_to_rgb(self, hex_color: str) -> tuple:
        """将十六进制颜色转换为RGB"""
        try:
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        except Exception:
            return (255, 255, 255)  # 默认白色
    
    def _is_dark_color(self, hex_color: str) -> bool:
        """判断颜色是否为深色"""
        try:
            rgb = self._hex_to_rgb(hex_color)
            # 使用亮度公式判断
            brightness = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000
            return brightness < 128
        except Exception:
            return False
    
    def _pil_to_qpixmap(self, pil_image: Image.Image) -> QPixmap:
        """将PIL图片转换为QPixmap"""
        try:
            # 转换为RGB模式
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')
            
            # 转换为QPixmap
            width, height = pil_image.size
            bytes_per_line = width * 3
            q_image = QImage(pil_image.tobytes(), width, height, bytes_per_line, QImage.Format.Format_RGB888)
            
            return QPixmap.fromImage(q_image)
        except Exception as e:
            self.logger.error(f"PIL转换QPixmap失败: {e}")
            return QPixmap()
    
    def set_audio_file(self, audio_path):
        """设置音频文件"""
        if os.path.exists(audio_path):
            self.current_audio_path = audio_path
            self.audio_info_label.setText(f"文件: {os.path.basename(audio_path)}")
            self.status_label.setText(f"音频已设置: {os.path.basename(audio_path)}")