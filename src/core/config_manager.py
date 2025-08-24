# -*- coding: utf-8 -*-
"""
配置管理器 - 负责加载、保存和管理应用程序配置
"""

import os
import sys
import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from copy import deepcopy


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file: str = "config.yaml"):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        # 获取应用程序所在目录
        if getattr(sys, 'frozen', False):
            # 打包后的应用
            app_dir = Path(sys.executable).parent
        else:
            # 开发环境
            app_dir = Path(__file__).parent.parent.parent
        
        # 尝试多个可能的配置文件位置
        possible_paths = [
            app_dir / config_file,  # 应用目录
            Path.cwd() / config_file,  # 当前工作目录
            Path(config_file),  # 相对路径
        ]
        
        self.config_file = None
        for path in possible_paths:
            if path.exists():
                self.config_file = path
                break
        
        # 如果都不存在，使用第一个路径作为默认
        if self.config_file is None:
            self.config_file = possible_paths[0]
        
        self.config_data: Dict[str, Any] = {}
        self.logger = logging.getLogger(__name__)
        
        # 加载配置
        self.load_config()
    
    def load_config(self) -> bool:
        """
        加载配置文件
        
        Returns:
            bool: 是否成功加载
        """
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.config_data = yaml.safe_load(f) or {}
                self.logger.info(f"配置文件加载成功: {self.config_file}")
                return True
            else:
                self.logger.warning(f"配置文件不存在: {self.config_file}")
                self.config_data = {}
                return False
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            self.config_data = {}
            return False
    
    def save_config(self) -> bool:
        """
        保存配置到文件
        
        Returns:
            bool: 是否成功保存
        """
        try:
            # 确保配置文件目录存在
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                yaml.dump(self.config_data, f, 
                         default_flow_style=False, 
                         allow_unicode=True, 
                         indent=2)
            self.logger.info(f"配置文件保存成功: {self.config_file}")
            return True
        except Exception as e:
            self.logger.error(f"保存配置文件失败: {e}")
            return False
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值（支持点分隔的嵌套键）
        
        Args:
            key: 配置键，支持嵌套 (如: 'llm_providers.deepseek.api_key')
            default: 默认值
            
        Returns:
            配置值
        """
        try:
            keys = key.split('.')
            value = self.config_data
            
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
        except Exception:
            return default
    
    def set(self, key: str, value: Any) -> None:
        """
        设置配置值（支持点分隔的嵌套键）
        
        Args:
            key: 配置键
            value: 配置值
        """
        try:
            keys = key.split('.')
            data = self.config_data
            
            # 创建嵌套字典结构
            for k in keys[:-1]:
                if k not in data or not isinstance(data[k], dict):
                    data[k] = {}
                data = data[k]
            
            # 设置最终值
            data[keys[-1]] = value
            
        except Exception as e:
            self.logger.error(f"设置配置失败 {key}: {e}")
    
    def get_llm_providers(self) -> Dict[str, Any]:
        """获取大模型提供商配置"""
        return self.get('llm_providers', {})
    
    def get_current_llm_provider(self) -> Optional[Dict[str, Any]]:
        """获取当前选择的大模型提供商配置"""
        provider_name = self.get('selected_llm_provider')
        if provider_name:
            providers = self.get_llm_providers()
            return providers.get(provider_name)
        return None
    
    def set_llm_provider(self, provider_name: str, config: Dict[str, Any]) -> None:
        """设置大模型提供商配置"""
        self.set(f'llm_providers.{provider_name}', config)
    
    def get_tts_providers(self) -> Dict[str, Any]:
        """获取TTS提供商配置"""
        return self.get('tts_providers', {})
    
    def get_current_tts_provider(self) -> Optional[Dict[str, Any]]:
        """获取当前选择的TTS提供商配置"""
        provider_name = self.get('selected_tts_provider')
        if provider_name:
            providers = self.get_tts_providers()
            return providers.get(provider_name)
        return None
    
    def set_tts_provider(self, provider_name: str, config: Dict[str, Any]) -> None:
        """设置TTS提供商配置"""
        self.set(f'tts_providers.{provider_name}', config)
    
    def get_video_settings(self) -> Dict[str, Any]:
        """获取视频设置"""
        return self.get('video_settings', {})
    
    def get_text_style(self) -> Dict[str, Any]:
        """获取文字样式设置"""
        return self.get('text_style', {})
    
    def get_prompt_templates(self) -> Dict[str, str]:
        """获取提示词模板"""
        return self.get('prompt_templates', {})
    
    def get_current_prompt_template(self) -> Optional[str]:
        """获取当前选择的提示词模板"""
        template_name = self.get('selected_prompt_template')
        if template_name:
            templates = self.get_prompt_templates()
            return templates.get(template_name)
        return None
    
    def get_file_paths(self) -> Dict[str, str]:
        """获取文件路径配置"""
        return self.get('file_paths', {})
    
    def get_network_settings(self) -> Dict[str, Any]:
        """获取网络设置"""
        return self.get('network', {})
    
    def get_app_settings(self) -> Dict[str, Any]:
        """获取应用程序设置"""
        return self.get('app_settings', {})
    
    def add_custom_llm_provider(self, name: str, api_url: str, api_key: str, model: str) -> None:
        """添加自定义大模型提供商"""
        custom_providers = self.get('llm_providers.custom', [])
        
        # 检查是否已存在
        for provider in custom_providers:
            if provider.get('name') == name:
                # 更新现有提供商
                provider.update({
                    'api_url': api_url,
                    'api_key': api_key,
                    'model': model,
                    'enabled': True
                })
                self.set('llm_providers.custom', custom_providers)
                return
        
        # 添加新提供商
        new_provider = {
            'name': name,
            'api_url': api_url,
            'api_key': api_key,
            'model': model,
            'enabled': True
        }
        custom_providers.append(new_provider)
        self.set('llm_providers.custom', custom_providers)
    
    def remove_custom_llm_provider(self, name: str) -> bool:
        """删除自定义大模型提供商"""
        custom_providers = self.get('llm_providers.custom', [])
        original_length = len(custom_providers)
        
        custom_providers = [p for p in custom_providers if p.get('name') != name]
        
        if len(custom_providers) < original_length:
            self.set('llm_providers.custom', custom_providers)
            return True
        return False
    
    def validate_config(self) -> Dict[str, list]:
        """
        验证配置的有效性
        
        Returns:
            dict: 验证结果，包含errors和warnings列表
        """
        errors = []
        warnings = []
        
        # 检查必要的配置项
        required_sections = ['llm_providers', 'tts_providers', 'video_settings', 'text_style']
        for section in required_sections:
            if not self.get(section):
                errors.append(f"缺少必要配置段: {section}")
        
        # 检查当前选择的提供商是否有效
        current_llm = self.get('selected_llm_provider')
        if current_llm:
            llm_config = self.get_current_llm_provider()
            if not llm_config:
                warnings.append(f"选择的大模型提供商 '{current_llm}' 不存在")
            elif not llm_config.get('api_key'):
                warnings.append(f"大模型提供商 '{current_llm}' 缺少API Key")
        
        current_tts = self.get('selected_tts_provider')
        if current_tts:
            tts_config = self.get_current_tts_provider()
            if not tts_config:
                warnings.append(f"选择的TTS提供商 '{current_tts}' 不存在")
        
        return {'errors': errors, 'warnings': warnings}
    
    def reset_to_default(self) -> None:
        """重置配置为默认值"""
        self.config_data = {}
        self.logger.info("配置已重置为默认值")
    
    def export_config(self, export_path: str) -> bool:
        """
        导出配置到指定路径
        
        Args:
            export_path: 导出路径
            
        Returns:
            bool: 是否成功导出
        """
        try:
            export_file = Path(export_path)
            export_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(export_file, 'w', encoding='utf-8') as f:
                yaml.dump(self.config_data, f, 
                         default_flow_style=False, 
                         allow_unicode=True, 
                         indent=2)
            
            self.logger.info(f"配置导出成功: {export_file}")
            return True
        except Exception as e:
            self.logger.error(f"配置导出失败: {e}")
            return False
    
    def import_config(self, import_path: str) -> bool:
        """
        从指定路径导入配置
        
        Args:
            import_path: 导入路径
            
        Returns:
            bool: 是否成功导入
        """
        try:
            import_file = Path(import_path)
            if not import_file.exists():
                self.logger.error(f"导入文件不存在: {import_file}")
                return False
            
            with open(import_file, 'r', encoding='utf-8') as f:
                imported_config = yaml.safe_load(f)
            
            if imported_config:
                self.config_data = imported_config
                self.logger.info(f"配置导入成功: {import_file}")
                return True
            else:
                self.logger.error("导入的配置文件为空")
                return False
        except Exception as e:
            self.logger.error(f"配置导入失败: {e}")
            return False


# 全局配置管理器实例
config_manager = ConfigManager()