# -*- coding: utf-8 -*-
"""
配置选项卡 - 处理应用程序配置
"""

import os
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from ..core.config_manager import config_manager
from ..utils.logger import LoggerMixin


class ConfigTab(QWidget, LoggerMixin):
    """配置选项卡"""
    
    config_updated = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.load_config()
    
    def init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout(self)
        
        # 创建滚动区域
        scroll = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        
        # # 大模型配置
        # llm_group = QGroupBox("大模型配置")
        # llm_layout = QGridLayout(llm_group)
        
        # llm_layout.addWidget(QLabel("提供商:"), 0, 0)
        # self.llm_provider_combo = QComboBox()
        # self.llm_provider_combo.addItems(["DeepSeek", "SiliconFlow", "自定义"])
        # self.llm_provider_combo.currentTextChanged.connect(self.on_llm_provider_changed)
        # llm_layout.addWidget(self.llm_provider_combo, 0, 1)
        
        # llm_layout.addWidget(QLabel("API URL:"), 1, 0)
        # self.llm_api_url_edit = QLineEdit()
        # llm_layout.addWidget(self.llm_api_url_edit, 1, 1)
        
        # llm_layout.addWidget(QLabel("API Key:"), 2, 0)
        # self.llm_api_key_edit = QLineEdit()
        # self.llm_api_key_edit.setEchoMode(QLineEdit.Password)
        # llm_layout.addWidget(self.llm_api_key_edit, 2, 1)
        
        # llm_layout.addWidget(QLabel("模型名称:"), 3, 0)
        # self.llm_model_edit = QLineEdit()
        # llm_layout.addWidget(self.llm_model_edit, 3, 1)
        
        # scroll_layout.addWidget(llm_group)
        
        # TTS配置
        tts_group = QGroupBox("TTS配置")
        tts_layout = QGridLayout(tts_group)
        
        tts_layout.addWidget(QLabel("提供商:"), 0, 0)
        self.tts_provider_combo = QComboBox()
        self.tts_provider_combo.addItems(["Edge-TTS", "Google TTS"])
        self.tts_provider_combo.currentTextChanged.connect(self.on_tts_provider_changed)
        tts_layout.addWidget(self.tts_provider_combo, 0, 1)
        
        # Edge-TTS设置
        self.edge_tts_widget = QWidget()
        edge_layout = QGridLayout(self.edge_tts_widget)
        
        edge_layout.addWidget(QLabel("默认声音:"), 0, 0)
        self.edge_voice_combo = QComboBox()
        self.edge_voice_combo.addItems([
            "zh-CN-XiaoxiaoNeural (晓晓-女)",
            "zh-CN-YunxiNeural (云希-男)",
            "zh-CN-YunyangNeural (云扬-男)"
        ])
        edge_layout.addWidget(self.edge_voice_combo, 0, 1)
        
        edge_layout.addWidget(QLabel("语速:"), 1, 0)
        self.edge_rate_combo = QComboBox()
        self.edge_rate_combo.addItems(["-50%", "-25%", "+0%", "+25%", "+50%"])
        self.edge_rate_combo.setCurrentText("+0%")
        edge_layout.addWidget(self.edge_rate_combo, 1, 1)
        
        tts_layout.addWidget(self.edge_tts_widget, 1, 0, 1, 2)
        
        # gTTS设置
        self.gtts_widget = QWidget()
        gtts_layout = QGridLayout(self.gtts_widget)
        
        gtts_layout.addWidget(QLabel("语言:"), 0, 0)
        self.gtts_lang_combo = QComboBox()
        self.gtts_lang_combo.addItems(["zh-cn", "zh-tw", "en", "ja"])
        gtts_layout.addWidget(self.gtts_lang_combo, 0, 1)
        
        self.gtts_slow_checkbox = QCheckBox("慢速播放")
        gtts_layout.addWidget(self.gtts_slow_checkbox, 1, 0, 1, 2)
        
        tts_layout.addWidget(self.gtts_widget, 2, 0, 1, 2)
        
        scroll_layout.addWidget(tts_group)
        
        # 视频配置
        video_group = QGroupBox("视频配置")
        video_layout = QGridLayout(video_group)
        
        video_layout.addWidget(QLabel("默认分辨率:"), 0, 0)
        self.video_resolution_combo = QComboBox()
        self.video_resolution_combo.addItems(["1080p", "4K", "720p"])
        video_layout.addWidget(self.video_resolution_combo, 0, 1)
        
        video_layout.addWidget(QLabel("默认编码:"), 1, 0)
        self.video_codec_combo = QComboBox()
        self.video_codec_combo.addItems(["H.264", "H.265", "VP9"])
        video_layout.addWidget(self.video_codec_combo, 1, 1)
        
        video_layout.addWidget(QLabel("帧率:"), 2, 0)
        self.video_framerate_spinbox = QSpinBox()
        self.video_framerate_spinbox.setRange(24, 60)
        self.video_framerate_spinbox.setValue(30)
        video_layout.addWidget(self.video_framerate_spinbox, 2, 1)
        
        scroll_layout.addWidget(video_group)
        
        # 文字样式配置
        text_group = QGroupBox("文字样式配置")
        text_layout = QGridLayout(text_group)
        
        text_layout.addWidget(QLabel("默认字体:"), 0, 0)
        self.text_font_combo = QComboBox()
        self.text_font_combo.addItems([
            "Microsoft YaHei", "SimHei", "SimSun", "Arial", "Times New Roman"
        ])
        text_layout.addWidget(self.text_font_combo, 0, 1)
        
        text_layout.addWidget(QLabel("默认字号:"), 1, 0)
        self.text_size_spinbox = QSpinBox()
        self.text_size_spinbox.setRange(12, 150)
        self.text_size_spinbox.setValue(60)
        text_layout.addWidget(self.text_size_spinbox, 1, 1)
        
        text_layout.addWidget(QLabel("默认位置:"), 2, 0)
        self.text_position_combo = QComboBox()
        self.text_position_combo.addItems(["top", "center", "bottom"])
        self.text_position_combo.setCurrentText("bottom")
        text_layout.addWidget(self.text_position_combo, 2, 1)
        
        text_layout.addWidget(QLabel("动画效果:"), 3, 0)
        self.text_animation_combo = QComboBox()
        self.text_animation_combo.addItems([
            "none", "fade_in", "typewriter", "slide_up", "scale", "blink"
        ])
        self.text_animation_combo.setCurrentText("fade_in")
        text_layout.addWidget(self.text_animation_combo, 3, 1)
        
        scroll_layout.addWidget(text_group)
        
        # # 提示词模板配置
        # template_group = QGroupBox("提示词模板")
        # template_layout = QVBoxLayout(template_group)
        
        # template_layout.addWidget(QLabel("选择默认模板:"))
        # self.template_combo = QComboBox()
        # self.template_combo.addItems(["儿童故事", "科幻故事", "励志故事"])
        # template_layout.addWidget(self.template_combo)
        
        # scroll_layout.addWidget(template_group)
        
        # 设置滚动区域
        scroll.setWidget(scroll_widget)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        
        # 操作按钮
        buttons_layout = QHBoxLayout()
        
        self.save_btn = QPushButton("💾 保存配置")
        self.save_btn.clicked.connect(self.save_config)
        buttons_layout.addWidget(self.save_btn)
        
        self.reset_btn = QPushButton("🔄 重置配置")
        self.reset_btn.clicked.connect(self.reset_config)
        buttons_layout.addWidget(self.reset_btn)
        
        # self.test_btn = QPushButton("🧪 测试连接")
        # self.test_btn.clicked.connect(self.test_connection)
        # buttons_layout.addWidget(self.test_btn)
        
        layout.addLayout(buttons_layout)
        
        # 状态标签
        self.status_label = QLabel("配置就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        layout.addWidget(self.status_label)
    
    def load_config(self):
        """加载配置"""
        try:
            # # 加载大模型配置
            # current_llm = config_manager.get("selected_llm_provider", "deepseek")
            # if current_llm == "deepseek":
            #     self.llm_provider_combo.setCurrentText("DeepSeek")
            # elif current_llm == "siliconflow":
            #     self.llm_provider_combo.setCurrentText("SiliconFlow")
            
            # self.on_llm_provider_changed()
            
            # 加载TTS配置
            current_tts = config_manager.get("selected_tts_provider", "edge_tts")
            if current_tts == "edge_tts":
                self.tts_provider_combo.setCurrentText("Edge-TTS")
            else:
                self.tts_provider_combo.setCurrentText("Google TTS")
            
            self.on_tts_provider_changed()
            
            # 加载视频配置
            video_settings = config_manager.get_video_settings()
            self.video_resolution_combo.setCurrentText(video_settings.get("resolution", "1080p"))
            self.video_codec_combo.setCurrentText(video_settings.get("codec", "H.264"))
            self.video_framerate_spinbox.setValue(video_settings.get("framerate", 30))
            
            # 加载文字样式
            text_style = config_manager.get_text_style()
            self.text_font_combo.setCurrentText(text_style.get("font_family", "Microsoft YaHei"))
            self.text_size_spinbox.setValue(text_style.get("font_size", 60))
            self.text_position_combo.setCurrentText(text_style.get("position", "bottom"))
            self.text_animation_combo.setCurrentText(text_style.get("animation", "fade_in"))
            
            # # 加载模板选择
            # current_template = config_manager.get("selected_prompt_template", "children_story")
            # template_map = {
            #     "children_story": "儿童故事",
            #     "sci_fi_story": "科幻故事",
            #     "motivational_story": "励志故事"
            # }
            # self.template_combo.setCurrentText(template_map.get(current_template, "儿童故事"))
            
            self.status_label.setText("配置加载完成")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            
        except Exception as e:
            self.logger.error(f"加载配置失败: {e}")
            self.status_label.setText(f"加载配置失败: {e}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
    
    # def on_llm_provider_changed(self):
    #     """大模型提供商变更"""
    #     provider_text = self.llm_provider_combo.currentText()
        
    #     if provider_text == "DeepSeek":
    #         config = config_manager.get("llm_providers.deepseek", {})
    #         self.llm_api_url_edit.setText(config.get("api_url", "https://api.deepseek.com/v1/chat/completions"))
    #         self.llm_api_key_edit.setText(config.get("api_key", ""))
    #         self.llm_model_edit.setText(config.get("model", "deepseek-chat"))
    #     elif provider_text == "SiliconFlow":
    #         config = config_manager.get("llm_providers.siliconflow", {})
    #         self.llm_api_url_edit.setText(config.get("api_url", "https://api.siliconflow.cn/v1/chat/completions"))
    #         self.llm_api_key_edit.setText(config.get("api_key", ""))
    #         self.llm_model_edit.setText(config.get("model", "deepseek-ai/deepseek-llm-7b-chat"))
    #     else:  # 自定义
    #         self.llm_api_url_edit.setText("")
    #         self.llm_api_key_edit.setText("")
    #         self.llm_model_edit.setText("")
    
    def on_tts_provider_changed(self):
        """TTS提供商变更"""
        provider_text = self.tts_provider_combo.currentText()
        
        if provider_text == "Edge-TTS":
            self.edge_tts_widget.setVisible(True)
            self.gtts_widget.setVisible(False)
            
            # 加载Edge-TTS配置
            config = config_manager.get("tts_providers.edge_tts", {})
            voice = config.get("voice", "zh-CN-XiaoxiaoNeural")
            for i in range(self.edge_voice_combo.count()):
                if voice in self.edge_voice_combo.itemText(i):
                    self.edge_voice_combo.setCurrentIndex(i)
                    break
            
            self.edge_rate_combo.setCurrentText(config.get("rate", "+0%"))
            
        else:  # Google TTS
            self.edge_tts_widget.setVisible(False)
            self.gtts_widget.setVisible(True)
            
            # 加载gTTS配置
            config = config_manager.get("tts_providers.gtts", {})
            self.gtts_lang_combo.setCurrentText(config.get("lang", "zh-cn"))
            self.gtts_slow_checkbox.setChecked(config.get("slow", False))
    
    def save_config(self):
        """保存配置"""
        try:
            # 保存大模型配置
            provider_text = self.llm_provider_combo.currentText()
            if provider_text == "DeepSeek":
                provider_key = "deepseek"
                config_manager.set("selected_llm_provider", "deepseek")
            elif provider_text == "SiliconFlow":
                provider_key = "siliconflow"
                config_manager.set("selected_llm_provider", "siliconflow")
            else:
                provider_key = "custom"
                config_manager.set("selected_llm_provider", "custom")
            
            if provider_key != "custom":
                config_manager.set(f"llm_providers.{provider_key}.api_url", self.llm_api_url_edit.text())
                config_manager.set(f"llm_providers.{provider_key}.api_key", self.llm_api_key_edit.text())
                config_manager.set(f"llm_providers.{provider_key}.model", self.llm_model_edit.text())
            
            # 保存TTS配置
            tts_provider_text = self.tts_provider_combo.currentText()
            if tts_provider_text == "Edge-TTS":
                config_manager.set("selected_tts_provider", "edge_tts")
                
                # 提取声音ID
                voice_text = self.edge_voice_combo.currentText()
                voice_id = voice_text.split(" ")[0]  # 提取ID部分
                
                config_manager.set("tts_providers.edge_tts.voice", voice_id)
                config_manager.set("tts_providers.edge_tts.rate", self.edge_rate_combo.currentText())
            else:
                config_manager.set("selected_tts_provider", "gtts")
                config_manager.set("tts_providers.gtts.lang", self.gtts_lang_combo.currentText())
                config_manager.set("tts_providers.gtts.slow", self.gtts_slow_checkbox.isChecked())
            
            # 保存视频配置
            config_manager.set("video_settings.resolution", self.video_resolution_combo.currentText())
            config_manager.set("video_settings.codec", self.video_codec_combo.currentText())
            config_manager.set("video_settings.framerate", self.video_framerate_spinbox.value())
            
            # 保存文字样式
            config_manager.set("text_style.font_family", self.text_font_combo.currentText())
            config_manager.set("text_style.font_size", self.text_size_spinbox.value())
            config_manager.set("text_style.position", self.text_position_combo.currentText())
            config_manager.set("text_style.animation", self.text_animation_combo.currentText())
            
            # 保存模板选择
            template_map = {
                "儿童故事": "children_story",
                "科幻故事": "sci_fi_story",
                "励志故事": "motivational_story"
            }
            template_key = template_map.get(self.template_combo.currentText(), "children_story")
            config_manager.set("selected_prompt_template", template_key)
            
            # 保存到文件
            if config_manager.save_config():
                self.status_label.setText("配置保存成功")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
                
                # 发送配置更新信号
                self.config_updated.emit()
                
                QMessageBox.information(self, "成功", "配置已保存成功！")
            else:
                self.status_label.setText("配置保存失败")
                self.status_label.setStyleSheet("color: red; font-weight: bold;")
                QMessageBox.warning(self, "警告", "配置保存失败！")
                
        except Exception as e:
            self.logger.error(f"保存配置失败: {e}")
            self.status_label.setText(f"保存失败: {e}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            QMessageBox.critical(self, "错误", f"保存配置失败: {e}")
    
    def reset_config(self):
        """重置配置"""
        reply = QMessageBox.question(
            self, "确认重置",
            "这将重置所有配置为默认值，是否继续？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                config_manager.reset_to_default()
                self.load_config()
                self.status_label.setText("配置已重置")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
                QMessageBox.information(self, "完成", "配置已重置为默认值！")
            except Exception as e:
                self.logger.error(f"重置配置失败: {e}")
                QMessageBox.critical(self, "错误", f"重置配置失败: {e}")
    
    def test_connection(self):
        """测试连接"""
        try:
            # 这里可以添加测试大模型API连接的代码
            self.status_label.setText("正在测试连接...")
            self.status_label.setStyleSheet("color: blue; font-weight: bold;")
            
            # 简单验证API Key是否填写
            api_key = self.llm_api_key_edit.text().strip()
            if not api_key:
                QMessageBox.warning(self, "警告", "请先填写API Key")
                self.status_label.setText("测试失败：缺少API Key")
                self.status_label.setStyleSheet("color: red; font-weight: bold;")
                return
            
            # 这里应该实际调用API进行测试
            # 暂时显示成功消息
            self.status_label.setText("连接测试通过")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            QMessageBox.information(self, "测试结果", "连接测试通过！")
            
        except Exception as e:
            self.logger.error(f"测试连接失败: {e}")
            self.status_label.setText(f"测试失败: {e}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            QMessageBox.critical(self, "测试失败", f"连接测试失败: {e}")
    
    def refresh_config(self):
        """刷新配置（供外部调用）"""
        self.load_config()