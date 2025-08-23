# -*- coding: utf-8 -*-
"""
故事生成器 - 使用大模型生成故事内容
"""

import json
import asyncio
import aiohttp
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, AsyncGenerator, Callable
from dataclasses import dataclass

from ..utils.logger import LoggerMixin
from .config_manager import config_manager


@dataclass
class StoryGenerationRequest:
    """故事生成请求"""
    prompt: str
    template_name: str
    theme: str = ""
    max_tokens: int = 2000
    temperature: float = 0.7


@dataclass
class StoryGenerationResult:
    """故事生成结果"""
    content: str
    request: StoryGenerationRequest
    generated_at: datetime
    provider: str
    model: str
    success: bool
    error_message: str = ""


class StoryGenerator(LoggerMixin):
    """故事生成器"""
    
    def __init__(self):
        """初始化故事生成器"""
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()
    
    def get_prompt_with_theme(self, template_name: str, theme: str) -> str:
        """
        获取填充主题的提示词
        
        Args:
            template_name: 模板名称
            theme: 主题内容
            
        Returns:
            str: 填充后的提示词
        """
        templates = config_manager.get_prompt_templates()
        template = templates.get(template_name, "")
        
        if not template:
            return theme
        
        try:
            return template.format(theme=theme)
        except KeyError:
            self.logger.warning(f"模板 {template_name} 缺少 {{theme}} 占位符")
            return f"{template}\n\n{theme}"
    
    def _build_openai_request(self, prompt: str, request: StoryGenerationRequest) -> Dict[str, Any]:
        """
        构建OpenAI格式的请求
        
        Args:
            prompt: 完整提示词
            request: 生成请求
            
        Returns:
            dict: 请求数据
        """
        provider_config = config_manager.get_current_llm_provider()
        if not provider_config:
            raise ValueError("未找到有效的大模型提供商配置")
        
        return {
            "model": provider_config.get("model", ""),
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "stream": True
        }
    
    def _get_request_headers(self) -> Dict[str, str]:
        """获取请求头"""
        provider_config = config_manager.get_current_llm_provider()
        if not provider_config:
            raise ValueError("未找到有效的大模型提供商配置")
        
        api_key = provider_config.get("api_key", "")
        if not api_key:
            raise ValueError("API Key未配置")
        
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    async def generate_story_stream(
        self, 
        request: StoryGenerationRequest,
        progress_callback: Optional[Callable[[str], None]] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式生成故事
        
        Args:
            request: 生成请求
            progress_callback: 进度回调函数
            
        Yields:
            str: 生成的文本片段
        """
        if not self.session:
            raise RuntimeError("Session未初始化，请使用async with语句")
        
        # 获取提供商配置
        provider_config = config_manager.get_current_llm_provider()
        if not provider_config:
            raise ValueError("未找到有效的大模型提供商配置")
        
        api_url = provider_config.get("api_url", "")
        if not api_url:
            raise ValueError("API URL未配置")
        
        # 构建完整提示词
        full_prompt = self.get_prompt_with_theme(request.template_name, request.theme)
        if request.prompt:
            full_prompt = f"{full_prompt}\n\n{request.prompt}"
        
        # 构建请求
        request_data = self._build_openai_request(full_prompt, request)
        headers = self._get_request_headers()
        
        # 网络设置
        network_config = config_manager.get_network_settings()
        timeout = aiohttp.ClientTimeout(total=network_config.get("timeout", 30))
        
        retry_count = 0
        max_retries = network_config.get("retry_times", 3)
        
        while retry_count <= max_retries:
            try:
                async with self.session.post(
                    api_url,
                    json=request_data,
                    headers=headers,
                    timeout=timeout
                ) as response:
                    
                    if response.status != 200:
                        error_text = await response.text()
                        raise aiohttp.ClientResponseError(
                            request_info=response.request_info,
                            history=response.history,
                            status=response.status,
                            message=f"API请求失败: {error_text}"
                        )
                    
                    # 处理流式响应
                    async for line in response.content:
                        line = line.decode('utf-8').strip()
                        
                        if line.startswith('data: '):
                            data_str = line[6:]  # 去掉 'data: ' 前缀
                            
                            if data_str == '[DONE]':
                                break
                            
                            try:
                                data = json.loads(data_str)
                                choices = data.get('choices', [])
                                
                                if choices:
                                    delta = choices[0].get('delta', {})
                                    content = delta.get('content', '')
                                    
                                    if content:
                                        if progress_callback:
                                            progress_callback(content)
                                        yield content
                                        
                            except json.JSONDecodeError:
                                continue
                    
                    # 成功完成，跳出重试循环
                    break
                    
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                retry_count += 1
                self.logger.warning(f"请求失败 (第{retry_count}次重试): {e}")
                
                if retry_count > max_retries:
                    self.logger.error(f"达到最大重试次数，请求失败: {e}")
                    raise
                
                # 等待后重试
                await asyncio.sleep(1 * retry_count)
    
    async def generate_story(self, request: StoryGenerationRequest) -> StoryGenerationResult:
        """
        生成完整故事
        
        Args:
            request: 生成请求
            
        Returns:
            StoryGenerationResult: 生成结果
        """
        provider_config = config_manager.get_current_llm_provider()
        provider_name = config_manager.get("selected_llm_provider", "unknown")
        model_name = provider_config.get("model", "unknown") if provider_config else "unknown"
        
        try:
            content_parts = []
            
            async for content in self.generate_story_stream(request):
                content_parts.append(content)
            
            full_content = ''.join(content_parts).strip()
            
            if not full_content:
                raise ValueError("生成的故事内容为空")
            
            result = StoryGenerationResult(
                content=full_content,
                request=request,
                generated_at=datetime.now(),
                provider=provider_name,
                model=model_name,
                success=True
            )
            
            self.logger.info(f"故事生成成功，长度: {len(full_content)} 字符")
            return result
            
        except Exception as e:
            self.logger.error(f"故事生成失败: {e}")
            
            result = StoryGenerationResult(
                content="",
                request=request,
                generated_at=datetime.now(),
                provider=provider_name,
                model=model_name,
                success=False,
                error_message=str(e)
            )
            return result
    
    def save_story(self, result: StoryGenerationResult, filename: Optional[str] = None) -> str:
        """
        保存故事到文件
        
        Args:
            result: 生成结果
            filename: 文件名，如果为空则自动生成
            
        Returns:
            str: 保存的文件路径
        """
        if not result.success:
            raise ValueError("无法保存失败的生成结果")
        
        # 获取故事保存目录
        stories_dir = Path(config_manager.get("file_paths.stories_dir", "src/data/stories"))
        stories_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成文件名
        if not filename:
            timestamp = result.generated_at.strftime("%Y%m%d_%H%M%S")
            template_name = result.request.template_name
            filename = f"story_{template_name}_{timestamp}.txt"
        
        # 确保文件名有正确的扩展名
        if not filename.endswith('.txt'):
            filename += '.txt'
        
        file_path = stories_dir / filename
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                # 写入元数据
                f.write(f"# 故事生成信息\n")
                f.write(f"# 生成时间: {result.generated_at.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"# 模板类型: {result.request.template_name}\n")
                f.write(f"# 主题: {result.request.theme}\n")
                f.write(f"# 提供商: {result.provider}\n")
                f.write(f"# 模型: {result.model}\n")
                f.write(f"# ========================================\n\n")
                
                # 写入故事内容
                f.write(result.content)
            
            self.logger.info(f"故事保存成功: {file_path}")
            return str(file_path)
            
        except Exception as e:
            self.logger.error(f"保存故事失败: {e}")
            raise
    
    def load_story(self, file_path: str) -> str:
        """
        从文件加载故事
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 故事内容
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 如果有元数据分隔符，只返回故事内容部分
            separator = "# ========================================\n\n"
            if separator in content:
                return content.split(separator, 1)[1]
            
            return content
            
        except Exception as e:
            self.logger.error(f"加载故事失败: {e}")
            raise
    
    def get_available_templates(self) -> Dict[str, str]:
        """
        获取可用的提示词模板
        
        Returns:
            dict: 模板名称到描述的映射
        """
        template_names = {
            "children_story": "儿童故事",
            "sci_fi_story": "科幻故事", 
            "motivational_story": "励志故事"
        }
        
        return template_names
    
    def validate_request(self, request: StoryGenerationRequest) -> bool:
        """
        验证生成请求的有效性
        
        Args:
            request: 生成请求
            
        Returns:
            bool: 是否有效
        """
        if not request.template_name:
            self.logger.error("模板名称不能为空")
            return False
        
        if request.template_name not in self.get_available_templates():
            self.logger.error(f"无效的模板名称: {request.template_name}")
            return False
        
        if not request.theme and not request.prompt:
            self.logger.error("主题或提示词不能同时为空")
            return False
        
        provider_config = config_manager.get_current_llm_provider()
        if not provider_config:
            self.logger.error("未配置大模型提供商")
            return False
        
        if not provider_config.get("api_key"):
            self.logger.error("API Key未配置")
            return False
        
        return True