# -*- coding: utf-8 -*-
"""
TTS语音生成选项卡 - 处理文字转语音功能
"""

import os
import asyncio
from pathlib import Path
from datetime import datetime
import re
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QTextEdit, QComboBox, QPushButton, QProgressBar,
    QGroupBox, QFileDialog, QMessageBox, QSplitter,
    QCheckBox, QSlider, QSpinBox, QFrame
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QFont
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from ..core.tts_generator import TTSGenerator
from ..core.config_manager import config_manager
from ..utils.logger import LoggerMixin


class TTSTab(QWidget, LoggerMixin):
    """TTS语音生成选项卡"""
    
    # 自定义信号
    audio_generated = Signal(str)  # 音频文件路径
    
    def __init__(self, task_manager, parent=None):
        super().__init__(parent)
        self.task_manager = task_manager
        self.tts_generator = TTSGenerator()
        self.current_thread = None
        
        # 音频播放器
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        
        self.current_audio_path = ""
        
        self.init_ui()
        self.load_config()
    
    def init_ui(self):
        """初始化用户界面"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter)
        
        # 左侧控制面板
        left_panel = self.create_control_panel()
        splitter.addWidget(left_panel)
        
        # 右侧文本和预览面板
        right_panel = self.create_text_panel()
        splitter.addWidget(right_panel)
        
        # 设置分割器比例
        splitter.setSizes([400, 600])
    
    def create_control_panel(self) -> QWidget:
        """创建控制面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # TTS提供商选择
        provider_group = QGroupBox("TTS提供商")
        provider_layout = QVBoxLayout(provider_group)
        
        self.provider_combo = QComboBox()
        self.provider_combo.addItem("Edge-TTS", "edge_tts")
        self.provider_combo.addItem("Google TTS", "gtts")
        self.provider_combo.currentTextChanged.connect(self.on_provider_changed)
        provider_layout.addWidget(self.provider_combo)
        
        layout.addWidget(provider_group)
        
        # 语音参数设置
        self.params_group = QGroupBox("语音参数")
        self.params_layout = QGridLayout(self.params_group)
        layout.addWidget(self.params_group)
        
        # 操作按钮组
        buttons_layout = QVBoxLayout()
        
        self.generate_btn = QPushButton("🎵 生成语音")
        self.generate_btn.setMinimumHeight(40)
        self.generate_btn.clicked.connect(self.generate_audio)
        buttons_layout.addWidget(self.generate_btn)
        
        self.stop_btn = QPushButton("⏹ 停止生成")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_generation)
        buttons_layout.addWidget(self.stop_btn)
        
        # 音频控制按钮
        audio_control_layout = QHBoxLayout()
        
        self.play_btn = QPushButton("▶ 播放")
        self.play_btn.setEnabled(False)
        self.play_btn.clicked.connect(self.play_audio)
        audio_control_layout.addWidget(self.play_btn)
        
        self.pause_btn = QPushButton("⏸ 暂停")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self.pause_audio)
        audio_control_layout.addWidget(self.pause_btn)
        
        self.stop_audio_btn = QPushButton("⏹ 停止")
        self.stop_audio_btn.setEnabled(False)
        self.stop_audio_btn.clicked.connect(self.stop_audio)
        audio_control_layout.addWidget(self.stop_audio_btn)
        
        buttons_layout.addLayout(audio_control_layout)
        
        self.save_btn = QPushButton("💾 保存音频")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.save_audio)
        buttons_layout.addWidget(self.save_btn)
        
        self.load_audio_btn = QPushButton("📂 加载音频")
        self.load_audio_btn.clicked.connect(self.load_audio)
        buttons_layout.addWidget(self.load_audio_btn)
        
        layout.addLayout(buttons_layout)
        
        # 添加弹性空间
        layout.addStretch()
        
        return panel
    
    def create_text_panel(self) -> QWidget:
        """创建文本面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 文本输入区域
        text_group = QGroupBox("文本内容")
        text_layout = QVBoxLayout(text_group)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        self.load_story_btn = QPushButton("📖 从故事加载")
        self.load_story_btn.clicked.connect(self.load_from_story)
        toolbar_layout.addWidget(self.load_story_btn)
        
        self.load_file_btn = QPushButton("📂 从文件加载")
        self.load_file_btn.clicked.connect(self.load_from_file)
        toolbar_layout.addWidget(self.load_file_btn)
        
        self.clear_btn = QPushButton("🗑 清空")
        self.clear_btn.clicked.connect(self.clear_text)
        toolbar_layout.addWidget(self.clear_btn)
        
        toolbar_layout.addStretch()
        
        # 字数统计
        self.char_count_label = QLabel("字符数: 0")
        toolbar_layout.addWidget(self.char_count_label)
        
        text_layout.addLayout(toolbar_layout)
        
        # 文本输入框
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("请输入要转换为语音的文本内容...")
        self.text_input.setFont(QFont("Microsoft YaHei", 11))
        self.text_input.textChanged.connect(self.update_char_count)
        text_layout.addWidget(self.text_input)
        
        layout.addWidget(text_group)
        
        # 进度和状态
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        layout.addWidget(self.status_label)
        
        # 音频信息
        self.audio_info_label = QLabel("")
        self.audio_info_label.setWordWrap(True)
        layout.addWidget(self.audio_info_label)
        
        return panel
    
    def create_voice_params_ui(self, provider: str):
        """创建语音参数UI"""
        # 清空现有参数
        for i in reversed(range(self.params_layout.count())):
            self.params_layout.itemAt(i).widget().setParent(None)
        
        row = 0
        
        if provider == "edge_tts":
            # 声音选择
            self.params_layout.addWidget(QLabel("声音:"), row, 0)
            self.voice_combo = QComboBox()
            self.load_voices()
            self.params_layout.addWidget(self.voice_combo, row, 1)
            row += 1
            
            # 语速
            self.params_layout.addWidget(QLabel("语速:"), row, 0)
            self.rate_combo = QComboBox()
            self.rate_combo.addItems(["-50%", "-25%", "+0%", "+25%", "+50%", "+100%"])
            self.rate_combo.setCurrentText("+0%")
            self.params_layout.addWidget(self.rate_combo, row, 1)
            row += 1
            
            # 音调
            self.params_layout.addWidget(QLabel("音调:"), row, 0)
            self.pitch_combo = QComboBox()
            self.pitch_combo.addItems(["-50Hz", "-25Hz", "+0Hz", "+25Hz", "+50Hz"])
            self.pitch_combo.setCurrentText("+0Hz")
            self.params_layout.addWidget(self.pitch_combo, row, 1)
            row += 1
            
            # 音量
            self.params_layout.addWidget(QLabel("音量:"), row, 0)
            self.volume_combo = QComboBox()
            self.volume_combo.addItems(["-50%", "-25%", "+0%", "+25%", "+50%"])
            self.volume_combo.setCurrentText("+0%")
            self.params_layout.addWidget(self.volume_combo, row, 1)
            
        elif provider == "gtts":
            # 语言选择
            self.params_layout.addWidget(QLabel("语言:"), row, 0)
            self.lang_combo = QComboBox()
            self.lang_combo.addItems([
                "中文（简体）", "中文（繁体）", "英语", "日语", "韩语", "法语", "德语", "西班牙语"
            ])
            self.lang_combo.setCurrentText("中文（简体）")
            self.params_layout.addWidget(self.lang_combo, row, 1)
            row += 1
            
            # 慢速播放
            self.slow_checkbox = QCheckBox("慢速播放")
            self.params_layout.addWidget(self.slow_checkbox, row, 0, 1, 2)
    
    def load_voices(self):
        """加载可用声音"""
        try:
            # 这里可以异步加载声音列表
            self.voice_combo.clear()
            
            # 添加常用的中文声音
            voices = [
                ("zh-CN-XiaoxiaoNeural", "晓晓（女）"),
                ("zh-CN-YunxiNeural", "云希（男）"),
                ("zh-CN-YunyangNeural", "云扬（男）"),
                ("zh-CN-XiaochenNeural", "晓辰（女）"),
                ("zh-CN-XiaohanNeural", "晓涵（女）"),
                ("zh-CN-XiaomengNeural", "晓梦（女）"),
                ("zh-CN-XiaomoNeural", "晓墨（女）"),
                ("zh-CN-XiaoqiuNeural", "晓秋（女）"),
                ("zh-CN-XiaoruiNeural", "晓睿（女）"),
                ("zh-CN-XiaoshuangNeural", "晓双（女）"),
                ("zh-CN-XiaoxuanNeural", "晓萱（女）"),
                ("zh-CN-XiaoyanNeural", "晓颜（女）"),
                ("zh-CN-XiaoyiNeural", "晓伊（女）"),
                ("zh-CN-XiaozhenNeural", "晓甄（女）"),
                ("zh-CN-YunfengNeural", "云枫（男）"),
                ("zh-CN-YunjianNeural", "云健（男）"),
                ("zh-CN-YunxiaNeural", "云夏（男）"),
                ("zh-CN-YunyeNeural", "云野（男）"),
                ("zh-CN-YunzeNeural", "云泽（男）")
            ]
            
            for voice_id, display_name in voices:
                self.voice_combo.addItem(display_name, voice_id)
            
            # 设置默认选择
            config = config_manager.get_current_tts_provider() or {}
            default_voice = config.get('voice', 'zh-CN-XiaoxiaoNeural')
            
            for i in range(self.voice_combo.count()):
                if self.voice_combo.itemData(i) == default_voice:
                    self.voice_combo.setCurrentIndex(i)
                    break
                    
        except Exception as e:
            self.logger.warning(f"加载声音列表失败: {e}")
    
    def load_config(self):
        """加载配置"""
        try:
            # 设置默认提供商
            default_provider = config_manager.get("selected_tts_provider", "edge_tts")
            for i in range(self.provider_combo.count()):
                if self.provider_combo.itemData(i) == default_provider:
                    self.provider_combo.setCurrentIndex(i)
                    break
            
            # 初始化参数UI
            self.on_provider_changed()
            
        except Exception as e:
            self.logger.error(f"加载配置失败: {e}")
    
    def on_provider_changed(self):
        """提供商变更时的处理"""
        provider = self.provider_combo.currentData()
        self.create_voice_params_ui(provider)
    
    def generate_audio(self):
        """生成音频"""
        try:
            # 验证输入
            if not self.validate_input():
                return
            
            # 获取文本内容
            text = self.text_input.toPlainText().strip()
            provider = self.provider_combo.currentData()
            
            # 获取语音参数
            voice_params = self.get_voice_params(provider)
            
            # 更新UI状态
            self.set_generating_state(True)
            self.status_label.setText("正在生成语音...")
            self.status_label.setStyleSheet("color: blue; font-weight: bold;")
            
            # 启动异步任务
            self.current_thread = self.task_manager.run_tts_generation(
                self.tts_generator,
                text,
                provider=provider,
                voice_params=voice_params,
                progress_callback=self.on_progress_updated,
                finished_callback=self.on_generation_finished,
                error_callback=self.on_generation_error
            )
            
        except Exception as e:
            self.logger.error(f"TTS生成启动失败: {e}")
            QMessageBox.critical(self, "错误", f"启动语音生成失败: {e}")
            self.set_generating_state(False)
    
    def validate_input(self) -> bool:
        """验证输入"""
        text = self.text_input.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "警告", "请输入要转换的文本内容")
            return False
        
        provider = self.provider_combo.currentData()
        if not self.tts_generator.validate_text_length(text, provider):
            max_length = 10000 if provider == "edge_tts" else 5000
            QMessageBox.warning(
                self, "警告", 
                f"文本长度超过{provider}的限制（{max_length}字符）\n"
                f"当前长度：{len(text)}字符"
            )
            return False
        
        return True
    
    def get_voice_params(self, provider: str) -> dict:
        """获取语音参数"""
        params = {}
        
        if provider == "edge_tts":
            params['voice'] = self.voice_combo.currentData()
            params['rate'] = self.rate_combo.currentText()
            params['pitch'] = self.pitch_combo.currentText()
            params['volume'] = self.volume_combo.currentText()
            
        elif provider == "gtts":
            lang_map = {
                "中文（简体）": "zh-cn",
                "中文（繁体）": "zh-tw",
                "英语": "en",
                "日语": "ja",
                "韩语": "ko",
                "法语": "fr",
                "德语": "de",
                "西班牙语": "es"
            }
            params['lang'] = lang_map.get(self.lang_combo.currentText(), "zh-cn")
            params['slow'] = self.slow_checkbox.isChecked()
        
        return params
    
    def on_progress_updated(self, progress: int):
        """进度更新"""
        self.progress_bar.setValue(progress)
    
    def on_generation_finished(self, result):
        """生成完成"""
        self.set_generating_state(False)
        
        if result.success:
            self.current_audio_path = result.audio_path
            
            self.status_label.setText(f"生成完成！时长: {result.duration:.2f}秒")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            
            # 显示音频信息
            file_size = os.path.getsize(result.audio_path) / 1024 / 1024  # MB
            self.audio_info_label.setText(
                f"音频文件: {os.path.basename(result.audio_path)}\n"
                f"时长: {result.duration:.2f}秒\n"
                f"大小: {file_size:.2f} MB"
            )
            
            # 启用播放和保存按钮
            self.play_btn.setEnabled(True)
            self.save_btn.setEnabled(True)
            
            # 发送信号
            self.audio_generated.emit(result.audio_path)
            
        else:
            self.status_label.setText(f"生成失败: {result.error_message}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            QMessageBox.critical(self, "生成失败", f"语音生成失败：\n{result.error_message}")
    
    def on_generation_error(self, error_message: str):
        """生成错误"""
        self.set_generating_state(False)
        self.status_label.setText(f"错误: {error_message}")
        self.status_label.setStyleSheet("color: red; font-weight: bold;")
        QMessageBox.critical(self, "错误", f"语音生成出错：\n{error_message}")
    
    def stop_generation(self):
        """停止生成"""
        if self.current_thread:
            self.current_thread.stop()
            self.current_thread = None
        
        self.set_generating_state(False)
        self.status_label.setText("已停止生成")
        self.status_label.setStyleSheet("color: orange; font-weight: bold;")
    
    def set_generating_state(self, generating: bool):
        """设置生成状态"""
        self.generate_btn.setEnabled(not generating)
        self.stop_btn.setEnabled(generating)
        self.progress_bar.setVisible(generating)
        
        if generating:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
        else:
            self.progress_bar.setValue(0)
    
    def play_audio(self):
        """播放音频"""
        if self.current_audio_path and os.path.exists(self.current_audio_path):
            try:
                self.media_player.setSource(QUrl.fromLocalFile(self.current_audio_path))
                self.media_player.play()
                
                self.play_btn.setEnabled(False)
                self.pause_btn.setEnabled(True)
                self.stop_audio_btn.setEnabled(True)
                
                # 连接播放完成信号
                self.media_player.mediaStatusChanged.connect(self.on_media_status_changed)
                
            except Exception as e:
                QMessageBox.warning(self, "警告", f"播放音频失败: {e}")
    
    def pause_audio(self):
        """暂停音频"""
        self.media_player.pause()
        self.play_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
    
    def stop_audio(self):
        """停止音频"""
        self.media_player.stop()
        self.play_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.stop_audio_btn.setEnabled(False)
    
    def on_media_status_changed(self, status):
        """媒体状态变更"""
        if status == QMediaPlayer.EndOfMedia:
            self.stop_audio()
    
    def save_audio(self):
        """保存音频"""
        if not self.current_audio_path:
            QMessageBox.warning(self, "警告", "没有可保存的音频文件")
            return
        
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存音频",
                f"语音_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3",
                "音频文件 (*.mp3)"
            )
            
            if file_path:
                import shutil
                shutil.copy2(self.current_audio_path, file_path)
                
                QMessageBox.information(self, "成功", "音频已保存成功！")
                self.status_label.setText(f"已保存到: {os.path.basename(file_path)}")
                
                # 发送信号
                self.audio_generated.emit(file_path)
                
        except Exception as e:
            self.logger.error(f"保存音频失败: {e}")
            QMessageBox.critical(self, "错误", f"保存音频失败: {e}")
    
    def load_audio(self):
        """加载音频文件"""
        try:
            # 获取默认音频目录
            audio_dir = Path(config_manager.get("file_paths.audio_dir", "data/audio"))
            audio_dir.mkdir(parents=True, exist_ok=True)
            
            file_path, _ = QFileDialog.getOpenFileName(
                self, "加载音频", 
                str(audio_dir), 
                "音频文件 (*.mp3 *.wav *.m4a);;所有文件 (*)"
            )
            
            if file_path:
                self.current_audio_path = file_path
                
                # 获取音频信息
                try:
                    from pydub import AudioSegment
                    audio = AudioSegment.from_file(file_path)
                    duration = len(audio) / 1000.0
                    file_size = os.path.getsize(file_path) / 1024 / 1024
                    
                    self.audio_info_label.setText(
                        f"音频文件: {os.path.basename(file_path)}\n"
                        f"时长: {duration:.2f}秒\n"
                        f"大小: {file_size:.2f} MB"
                    )
                    
                except Exception:
                    self.audio_info_label.setText(f"音频文件: {os.path.basename(file_path)}")
                
                self.play_btn.setEnabled(True)
                self.save_btn.setEnabled(True)
                
                self.status_label.setText(f"已加载: {os.path.basename(file_path)}")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
                
                # 发送信号
                self.audio_generated.emit(file_path)
                
        except Exception as e:
            self.logger.error(f"加载音频失败: {e}")
            QMessageBox.critical(self, "错误", f"加载音频失败: {e}")
    
    def load_from_story(self):
        """从故事文件加载文本"""
        try:
            # 获取默认故事目录
            stories_dir = Path(config_manager.get("file_paths.stories_dir", "data/stories"))
            stories_dir.mkdir(parents=True, exist_ok=True)
            
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择故事文件", 
                str(stories_dir), 
                "文本文件 (*.txt);;所有文件 (*)"
            )
            
            if file_path:
                story_content = self.tts_generator.load_story_text(file_path)
                self.text_input.setPlainText(story_content)
                
                self.status_label.setText(f"已加载故事: {os.path.basename(file_path)}")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
                
        except Exception as e:
            self.logger.error(f"加载故事失败: {e}")
            QMessageBox.critical(self, "错误", f"加载故事失败: {e}")
    
    def load_from_file(self):
        """从文件加载文本"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择文本文件", "", "文本文件 (*.txt);;所有文件 (*)"
            )
            
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                self.text_input.setPlainText(content)
                
                self.status_label.setText(f"已加载文件: {os.path.basename(file_path)}")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
                
        except Exception as e:
            self.logger.error(f"加载文本文件失败: {e}")
            QMessageBox.critical(self, "错误", f"加载文本文件失败: {e}")
    
    def clear_text(self):
        """清空文本"""
        self.text_input.clear()
        self.status_label.setText("已清空文本")
    
    def update_char_count(self):
        """更新字符数统计"""
        content = self.text_input.toPlainText()
        char_count = len(content)
        self.char_count_label.setText(f"字符数: {char_count}")
        
        # 检查是否超过限制
        provider = self.provider_combo.currentData()
        max_length = 10000 if provider == "edge_tts" else 5000
        
        if char_count > max_length:
            self.char_count_label.setStyleSheet("color: red; font-weight: bold;")
        else:
            self.char_count_label.setStyleSheet("color: black;")
    
    def clear_content(self):
        """清空内容"""
        self.text_input.clear()
        self.current_audio_path = ""
        self.audio_info_label.clear()
        self.play_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.status_label.setText("就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
    
    def on_config_updated(self):
        """配置更新时的处理"""
        self.load_config()
    
    def set_story_text(self, story_text: str, file_path: str = ""):
        """设置故事文本（供其他选项卡调用）"""
        # 移除HTML标签，只保留纯文本内容
        clean_text = self.remove_html_tags(story_text)
        self.text_input.setPlainText(clean_text)
        
        if file_path:
            self.status_label.setText(f"已从故事加载: {os.path.basename(file_path)}")
        else:
            self.status_label.setText("故事文本已设置")
        
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
    
    def remove_html_tags(self, text: str) -> str:
        """移除HTML标签，只保留纯文本内容"""
        try:
            # 移除HTML标签
            clean_text = re.sub(r'<[^>]+>', '', text)
            # 处理HTML实体
            clean_text = clean_text.replace('&lt;', '<')
            clean_text = clean_text.replace('&gt;', '>')
            clean_text = clean_text.replace('&amp;', '&')
            clean_text = clean_text.replace('&nbsp;', ' ')
            clean_text = clean_text.replace('&quot;', '"')
            clean_text = clean_text.replace('&#39;', "'")
            # 清理多余的空白字符
            clean_text = re.sub(r'\s+', ' ', clean_text).strip()
            return clean_text
        except Exception as e:
            self.logger.warning(f"清理HTML标签失败: {e}")
            return text
    
    def set_audio_file(self, audio_path: str):
        """设置音频文件（供其他选项卡调用）"""
        if os.path.exists(audio_path):
            self.current_audio_path = audio_path
            
            try:
                from pydub import AudioSegment
                audio = AudioSegment.from_file(audio_path)
                duration = len(audio) / 1000.0
                file_size = os.path.getsize(audio_path) / 1024 / 1024
                
                self.audio_info_label.setText(
                    f"音频文件: {os.path.basename(audio_path)}\n"
                    f"时长: {duration:.2f}秒\n"
                    f"大小: {file_size:.2f} MB"
                )
                
            except Exception:
                self.audio_info_label.setText(f"音频文件: {os.path.basename(audio_path)}")
            
            self.play_btn.setEnabled(True)
            self.save_btn.setEnabled(True)
            
            self.status_label.setText(f"音频已设置: {os.path.basename(audio_path)}")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")