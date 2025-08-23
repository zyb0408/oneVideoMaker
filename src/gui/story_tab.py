# -*- coding: utf-8 -*-
"""
故事生成选项卡 - 处理AI故事生成功能
"""

import os
from datetime import datetime
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QTextEdit, QComboBox, QPushButton, QProgressBar,
    QGroupBox, QFileDialog, QMessageBox, QSplitter,
    QScrollArea, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QTextCursor

from ..core.story_generator import StoryGenerator, StoryGenerationRequest
from ..core.config_manager import config_manager
from ..utils.logger import LoggerMixin


class StoryTab(QWidget, LoggerMixin):
    """故事生成选项卡"""
    
    # 自定义信号
    story_generated = Signal(str, str)  # 故事内容，文件路径
    
    def __init__(self, task_manager, parent=None):
        super().__init__(parent)
        self.task_manager = task_manager
        self.story_generator = StoryGenerator()
        self.current_thread = None
        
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
        
        # 右侧输出面板
        right_panel = self.create_output_panel()
        splitter.addWidget(right_panel)
        
        # 设置分割器比例
        splitter.setSizes([400, 600])
    
    def create_control_panel(self) -> QWidget:
        """创建控制面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 模板选择组
        template_group = QGroupBox("提示词模板")
        template_layout = QVBoxLayout(template_group)
        
        self.template_combo = QComboBox()
        self.load_templates()
        template_layout.addWidget(self.template_combo)
        
        layout.addWidget(template_group)
        
        # 主题输入组
        theme_group = QGroupBox("故事主题")
        theme_layout = QVBoxLayout(theme_group)
        
        self.theme_input = QTextEdit()
        self.theme_input.setMaximumHeight(100)
        self.theme_input.setPlaceholderText("请输入故事主题或关键词...")
        theme_layout.addWidget(self.theme_input)
        
        layout.addWidget(theme_group)
        
        # 自定义提示词组
        prompt_group = QGroupBox("自定义提示词（可选）")
        prompt_layout = QVBoxLayout(prompt_group)
        
        self.prompt_input = QTextEdit()
        self.prompt_input.setMaximumHeight(120)
        self.prompt_input.setPlaceholderText("可以输入额外的提示词来定制故事风格...")
        prompt_layout.addWidget(self.prompt_input)
        
        layout.addWidget(prompt_group)
        
        # 参数设置组
        params_group = QGroupBox("生成参数")
        params_layout = QGridLayout(params_group)
        
        # 最大长度
        params_layout.addWidget(QLabel("最大长度:"), 0, 0)
        self.max_tokens_combo = QComboBox()
        self.max_tokens_combo.addItems(["500", "1000", "1500", "2000", "3000"])
        self.max_tokens_combo.setCurrentText("2000")
        params_layout.addWidget(self.max_tokens_combo, 0, 1)
        
        # 创意程度
        params_layout.addWidget(QLabel("创意程度:"), 1, 0)
        self.temperature_combo = QComboBox()
        self.temperature_combo.addItems([
            "0.3 (保守)", "0.5 (平衡)", "0.7 (标准)", "0.9 (创意)", "1.0 (最大创意)"
        ])
        self.temperature_combo.setCurrentText("0.7 (标准)")
        params_layout.addWidget(self.temperature_combo, 1, 1)
        
        layout.addWidget(params_group)
        
        # 操作按钮组
        buttons_layout = QVBoxLayout()
        
        self.generate_btn = QPushButton("🚀 生成故事")
        self.generate_btn.setMinimumHeight(40)
        self.generate_btn.clicked.connect(self.generate_story)
        buttons_layout.addWidget(self.generate_btn)
        
        self.stop_btn = QPushButton("⏹ 停止生成")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_generation)
        buttons_layout.addWidget(self.stop_btn)
        
        self.save_btn = QPushButton("💾 保存故事")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.save_story)
        buttons_layout.addWidget(self.save_btn)
        
        self.load_btn = QPushButton("📂 加载故事")
        self.load_btn.clicked.connect(self.load_story)
        buttons_layout.addWidget(self.load_btn)
        
        layout.addLayout(buttons_layout)
        
        # 添加弹性空间
        layout.addStretch()
        
        return panel
    
    def create_output_panel(self) -> QWidget:
        """创建输出面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 输出区域标题
        title_layout = QHBoxLayout()
        title_label = QLabel("生成的故事")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        title_layout.addWidget(title_label)
        
        # 字数统计
        self.word_count_label = QLabel("字数: 0")
        title_layout.addWidget(self.word_count_label)
        title_layout.addStretch()
        
        layout.addLayout(title_layout)
        
        # 故事输出区域
        self.story_output = QTextEdit()
        self.story_output.setPlaceholderText("生成的故事将在这里显示...")
        self.story_output.setFont(QFont("Microsoft YaHei", 11))
        self.story_output.textChanged.connect(self.update_word_count)
        layout.addWidget(self.story_output)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        layout.addWidget(self.status_label)
        
        return panel
    
    def load_templates(self):
        """加载提示词模板"""
        try:
            templates = config_manager.get_prompt_templates()
            template_names = {
                "children_story": "儿童故事",
                "sci_fi_story": "科幻故事",
                "motivational_story": "励志故事"
            }
            
            self.template_combo.clear()
            for key, name in template_names.items():
                if key in templates:
                    self.template_combo.addItem(name, key)
            
            # 设置默认选择
            default_template = config_manager.get("selected_prompt_template", "children_story")
            for i in range(self.template_combo.count()):
                if self.template_combo.itemData(i) == default_template:
                    self.template_combo.setCurrentIndex(i)
                    break
                    
        except Exception as e:
            self.logger.error(f"加载模板失败: {e}")
            QMessageBox.warning(self, "警告", f"加载模板失败: {e}")
    
    def load_config(self):
        """加载配置"""
        try:
            # 验证配置
            validation = config_manager.validate_config()
            if validation['errors']:
                QMessageBox.critical(
                    self, "配置错误", 
                    f"配置验证失败：\n" + "\n".join(validation['errors'])
                )
                return
            
            if validation['warnings']:
                QMessageBox.warning(
                    self, "配置警告",
                    f"配置存在问题：\n" + "\n".join(validation['warnings'])
                )
                
        except Exception as e:
            self.logger.error(f"加载配置失败: {e}")
    
    def generate_story(self):
        """生成故事"""
        try:
            # 验证输入
            if not self.validate_input():
                return
            
            # 获取输入参数
            template_name = self.template_combo.currentData()
            theme = self.theme_input.toPlainText().strip()
            prompt = self.prompt_input.toPlainText().strip()
            max_tokens = int(self.max_tokens_combo.currentText())
            
            # 解析创意程度
            temperature_text = self.temperature_combo.currentText()
            temperature = float(temperature_text.split()[0])
            
            # 创建生成请求
            request = StoryGenerationRequest(
                prompt=prompt,
                template_name=template_name,
                theme=theme,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            # 验证请求
            if not self.story_generator.validate_request(request):
                QMessageBox.warning(self, "错误", "请求参数验证失败，请检查配置")
                return
            
            # 更新UI状态
            self.set_generating_state(True)
            self.story_output.clear()
            self.status_label.setText("正在生成故事...")
            self.status_label.setStyleSheet("color: blue; font-weight: bold;")
            
            # 启动异步任务
            self.current_thread = self.task_manager.run_story_generation(
                self.story_generator,
                request,
                content_callback=self.on_content_received,
                finished_callback=self.on_generation_finished,
                error_callback=self.on_generation_error
            )
            
        except Exception as e:
            self.logger.error(f"故事生成启动失败: {e}")
            QMessageBox.critical(self, "错误", f"启动故事生成失败: {e}")
            self.set_generating_state(False)
    
    def validate_input(self) -> bool:
        """验证输入"""
        if not self.template_combo.currentData():
            QMessageBox.warning(self, "警告", "请选择一个提示词模板")
            return False
        
        theme = self.theme_input.toPlainText().strip()
        prompt = self.prompt_input.toPlainText().strip()
        
        if not theme and not prompt:
            QMessageBox.warning(self, "警告", "请输入故事主题或自定义提示词")
            return False
        
        return True
    
    def on_content_received(self, content: str):
        """接收到流式内容"""
        cursor = self.story_output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(content)
        self.story_output.setTextCursor(cursor)
        
        # 自动滚动到底部
        scrollbar = self.story_output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def on_generation_finished(self, result):
        """生成完成"""
        self.set_generating_state(False)
        
        if result.success:
            self.status_label.setText(f"生成完成！字数: {len(result.content)}")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            
            # 启用保存按钮
            self.save_btn.setEnabled(True)
            
            # 发送信号
            self.story_generated.emit(result.content, "")
            
        else:
            self.status_label.setText(f"生成失败: {result.error_message}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            QMessageBox.critical(self, "生成失败", f"故事生成失败：\n{result.error_message}")
    
    def on_generation_error(self, error_message: str):
        """生成错误"""
        self.set_generating_state(False)
        self.status_label.setText(f"错误: {error_message}")
        self.status_label.setStyleSheet("color: red; font-weight: bold;")
        QMessageBox.critical(self, "错误", f"故事生成出错：\n{error_message}")
    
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
            self.progress_bar.setRange(0, 0)  # 无限进度条
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
    
    def save_story(self):
        """保存故事"""
        try:
            story_content = self.story_output.toPlainText().strip()
            if not story_content:
                QMessageBox.warning(self, "警告", "没有可保存的故事内容")
                return
            
            # 选择保存路径
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存故事", 
                f"故事_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                "文本文件 (*.txt)"
            )
            
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(story_content)
                
                QMessageBox.information(self, "成功", "故事已保存成功！")
                self.status_label.setText(f"已保存到: {os.path.basename(file_path)}")
                
                # 发送信号
                self.story_generated.emit(story_content, file_path)
                
        except Exception as e:
            self.logger.error(f"保存故事失败: {e}")
            QMessageBox.critical(self, "错误", f"保存故事失败: {e}")
    
    def load_story(self):
        """加载故事"""
        try:
            # 获取默认故事目录
            stories_dir = Path(config_manager.get("file_paths.stories_dir", "data/stories"))
            stories_dir.mkdir(parents=True, exist_ok=True)
            
            file_path, _ = QFileDialog.getOpenFileName(
                self, "加载故事", 
                str(stories_dir), 
                "文本文件 (*.txt);;所有文件 (*)"
            )
            
            if file_path:
                story_content = self.story_generator.load_story(file_path)
                self.story_output.setPlainText(story_content)
                
                self.status_label.setText(f"已加载: {os.path.basename(file_path)}")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
                
                # 启用保存按钮
                self.save_btn.setEnabled(True)
                
                # 发送信号
                self.story_generated.emit(story_content, file_path)
                
        except Exception as e:
            self.logger.error(f"加载故事失败: {e}")
            QMessageBox.critical(self, "错误", f"加载故事失败: {e}")
    
    def update_word_count(self):
        """更新字数统计"""
        content = self.story_output.toPlainText()
        word_count = len(content)
        self.word_count_label.setText(f"字数: {word_count}")
    
    def clear_content(self):
        """清空内容"""
        self.theme_input.clear()
        self.prompt_input.clear()
        self.story_output.clear()
        self.save_btn.setEnabled(False)
        self.status_label.setText("就绪")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
    
    def on_config_updated(self):
        """配置更新时的处理"""
        self.load_templates()
        self.load_config()
    
    def set_story_text(self, story_text: str, file_path: str = ""):
        """设置故事文本（供其他选项卡调用）"""
        self.story_output.setPlainText(story_text)
        self.save_btn.setEnabled(True)
        
        if file_path:
            self.status_label.setText(f"已加载: {os.path.basename(file_path)}")
        else:
            self.status_label.setText("故事内容已设置")
        
        self.status_label.setStyleSheet("color: green; font-weight: bold;")