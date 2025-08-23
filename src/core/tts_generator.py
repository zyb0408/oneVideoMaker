# -*- coding: utf-8 -*-
"""
TTS语音生成器 - 支持Edge-TTS和gTTS
"""

import asyncio
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
from abc import ABC, abstractmethod

# TTS相关导入
try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

from pydub import AudioSegment
from ..utils.logger import LoggerMixin
from .config_manager import config_manager


@dataclass
class TTSRequest:
    """TTS生成请求"""
    text: str
    provider: str  # edge_tts 或 gtts
    voice: Optional[str] = None
    rate: Optional[str] = None
    pitch: Optional[str] = None
    volume: Optional[str] = None
    lang: Optional[str] = None
    slow: bool = False


@dataclass
class TTSResult:
    """TTS生成结果"""
    audio_path: str
    request: TTSRequest
    generated_at: datetime
    duration: float  # 音频时长（秒）
    success: bool
    error_message: str = ""


class TTSProvider(ABC):
    """TTS提供商抽象基类"""
    
    @abstractmethod
    async def generate_audio(self, request: TTSRequest, output_path: str) -> TTSResult:
        """生成音频文件"""
        pass
    
    @abstractmethod
    def get_available_voices(self) -> List[Dict[str, str]]:
        """获取可用的声音列表"""
        pass
    
    @abstractmethod
    def validate_request(self, request: TTSRequest) -> bool:
        """验证请求参数"""
        pass


class EdgeTTSProvider(TTSProvider, LoggerMixin):
    """Edge-TTS提供商"""
    
    def __init__(self):
        """初始化Edge-TTS提供商"""
        if edge_tts is None:
            raise ImportError("edge-tts未安装，请运行: pip install edge-tts")
    
    async def generate_audio(self, request: TTSRequest, output_path: str) -> TTSResult:
        """
        使用Edge-TTS生成音频
        
        Args:
            request: TTS请求
            output_path: 输出文件路径
            
        Returns:
            TTSResult: 生成结果
        """
        try:
            # 获取配置参数
            config = config_manager.get_current_tts_provider()
            if not config:
                config = config_manager.get('tts_providers.edge_tts', {})
            
            voice = request.voice or config.get('voice', 'zh-CN-XiaoxiaoNeural')
            rate = request.rate or config.get('rate', '+0%')
            pitch = request.pitch or config.get('pitch', '+0Hz')
            volume = request.volume or config.get('volume', '+0%')
            
            # 构建SSML文本
            ssml_text = self._build_ssml(request.text, voice, rate, pitch, volume)
            
            # 创建Edge-TTS通信对象
            communicate = edge_tts.Communicate(ssml_text, voice)
            
            # 生成音频
            await communicate.save(output_path)
            
            # 获取音频时长
            duration = self._get_audio_duration(output_path)
            
            result = TTSResult(
                audio_path=output_path,
                request=request,
                generated_at=datetime.now(),
                duration=duration,
                success=True
            )
            
            self.logger.info(f"Edge-TTS音频生成成功: {output_path}, 时长: {duration:.2f}秒")
            return result
            
        except Exception as e:
            self.logger.error(f"Edge-TTS音频生成失败: {e}")
            return TTSResult(
                audio_path="",
                request=request,
                generated_at=datetime.now(),
                duration=0.0,
                success=False,
                error_message=str(e)
            )
    
    def _build_ssml(self, text: str, voice: str, rate: str, pitch: str, volume: str) -> str:
        """
        构建SSML格式的文本
        
        Args:
            text: 原始文本
            voice: 声音
            rate: 语速
            pitch: 音调
            volume: 音量
            
        Returns:
            str: SSML格式文本
        """
        return f"""{text}""".strip()
        # return f"""
        # <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="zh-CN">
        #     <voice name="{voice}">
        #         <prosody rate="{rate}" pitch="{pitch}" volume="{volume}">
        #             {text}
        #         </prosody>
        #     </voice>
        # </speak>
        # """.strip()
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """获取音频时长"""
        try:
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0  # 转换为秒
        except Exception as e:
            self.logger.warning(f"无法获取音频时长: {e}")
            return 0.0
    
    async def get_available_voices(self) -> List[Dict[str, str]]:
        """获取可用的Edge-TTS声音列表"""
        try:
            voices = await edge_tts.list_voices()
            
            # 过滤中文声音
            chinese_voices = []
            for voice in voices:
                if 'zh-CN' in voice['Locale'] or 'zh-TW' in voice['Locale']:
                    chinese_voices.append({
                        'name': voice['Name'],
                        'display_name': voice['FriendlyName'],
                        'gender': voice['Gender'],
                        'locale': voice['Locale']
                    })
            
            return chinese_voices
            
        except Exception as e:
            self.logger.error(f"获取Edge-TTS声音列表失败: {e}")
            # 返回默认声音列表
            return [
                {
                    'name': 'zh-CN-XiaoxiaoNeural',
                    'display_name': '晓晓 (女)',
                    'gender': 'Female',
                    'locale': 'zh-CN'
                },
                {
                    'name': 'zh-CN-YunxiNeural',
                    'display_name': '云希 (男)',
                    'gender': 'Male', 
                    'locale': 'zh-CN'
                }
            ]
    
    def validate_request(self, request: TTSRequest) -> bool:
        """验证Edge-TTS请求参数"""
        if not request.text:
            self.logger.error("文本内容不能为空")
            return False
        
        if len(request.text) > 10000:  # Edge-TTS文本长度限制
            self.logger.error("文本长度超过限制（10000字符）")
            return False
        
        return True


class GTTSProvider(TTSProvider, LoggerMixin):
    """gTTS提供商"""
    
    def __init__(self):
        """初始化gTTS提供商"""
        if gTTS is None:
            raise ImportError("gTTS未安装，请运行: pip install gTTS")
    
    async def generate_audio(self, request: TTSRequest, output_path: str) -> TTSResult:
        """
        使用gTTS生成音频
        
        Args:
            request: TTS请求
            output_path: 输出文件路径
            
        Returns:
            TTSResult: 生成结果
        """
        try:
            # 获取配置参数
            config = config_manager.get_current_tts_provider()
            if not config:
                config = config_manager.get('tts_providers.gtts', {})
            
            lang = request.lang or config.get('lang', 'zh-cn')
            slow = request.slow if request.slow is not None else config.get('slow', False)
            
            # 在线程池中运行gTTS（因为它是同步的）
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, 
                self._generate_gtts_audio, 
                request.text, lang, slow, output_path
            )
            
            # 获取音频时长
            duration = self._get_audio_duration(output_path)
            
            result = TTSResult(
                audio_path=output_path,
                request=request,
                generated_at=datetime.now(),
                duration=duration,
                success=True
            )
            
            self.logger.info(f"gTTS音频生成成功: {output_path}, 时长: {duration:.2f}秒")
            return result
            
        except Exception as e:
            self.logger.error(f"gTTS音频生成失败: {e}")
            return TTSResult(
                audio_path="",
                request=request,
                generated_at=datetime.now(),
                duration=0.0,
                success=False,
                error_message=str(e)
            )
    
    def _generate_gtts_audio(self, text: str, lang: str, slow: bool, output_path: str):
        """生成gTTS音频（同步方法）"""
        tts = gTTS(text=text, lang=lang, slow=slow)
        tts.save(output_path)
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """获取音频时长"""
        try:
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0
        except Exception as e:
            self.logger.warning(f"无法获取音频时长: {e}")
            return 0.0
    
    def get_available_voices(self) -> List[Dict[str, str]]:
        """获取可用的gTTS语言列表"""
        return [
            {'code': 'zh-cn', 'name': '中文（简体）'},
            {'code': 'zh-tw', 'name': '中文（繁体）'},
            {'code': 'en', 'name': '英语'},
            {'code': 'ja', 'name': '日语'},
            {'code': 'ko', 'name': '韩语'},
            {'code': 'fr', 'name': '法语'},
            {'code': 'de', 'name': '德语'},
            {'code': 'es', 'name': '西班牙语'},
        ]
    
    def validate_request(self, request: TTSRequest) -> bool:
        """验证gTTS请求参数"""
        if not request.text:
            self.logger.error("文本内容不能为空")
            return False
        
        if len(request.text) > 5000:  # gTTS建议的文本长度限制
            self.logger.error("文本长度超过建议限制（5000字符）")
            return False
        
        return True


class TTSGenerator(LoggerMixin):
    """TTS语音生成器主类"""
    
    def __init__(self):
        """初始化TTS生成器"""
        self.providers: Dict[str, TTSProvider] = {}
        self._init_providers()
    
    def _init_providers(self):
        """初始化TTS提供商"""
        try:
            self.providers['edge_tts'] = EdgeTTSProvider()
        except ImportError as e:
            self.logger.warning(f"Edge-TTS提供商初始化失败: {e}")
        
        try:
            self.providers['gtts'] = GTTSProvider()
        except ImportError as e:
            self.logger.warning(f"gTTS提供商初始化失败: {e}")
        
        if not self.providers:
            raise RuntimeError("没有可用的TTS提供商")
    
    async def generate_audio(
        self, 
        text: str, 
        provider: Optional[str] = None,
        voice_params: Optional[Dict[str, Any]] = None,
        output_filename: Optional[str] = None
    ) -> TTSResult:
        """
        生成语音音频
        
        Args:
            text: 要转换的文本
            provider: TTS提供商名称
            voice_params: 语音参数
            output_filename: 输出文件名
            
        Returns:
            TTSResult: 生成结果
        """
        # 确定使用的提供商
        if not provider:
            provider = config_manager.get('selected_tts_provider', 'edge_tts')
        
        if provider not in self.providers:
            raise ValueError(f"不支持的TTS提供商: {provider}")
        
        tts_provider = self.providers[provider]
        
        # 构建请求
        voice_params = voice_params or {}
        request = TTSRequest(
            text=text,
            provider=provider,
            **voice_params
        )
        
        # 验证请求
        if not tts_provider.validate_request(request):
            raise ValueError("TTS请求参数验证失败")
        
        # 生成输出文件路径
        output_path = self._generate_output_path(output_filename)
        
        # 生成音频
        result = await tts_provider.generate_audio(request, output_path)
        
        return result
    
    def _generate_output_path(self, filename: Optional[str] = None) -> str:
        """生成输出文件路径"""
        audio_dir = Path(config_manager.get("file_paths.audio_dir", "src/data/audio"))
        audio_dir.mkdir(parents=True, exist_ok=True)
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"tts_audio_{timestamp}.mp3"
        
        if not filename.endswith('.mp3'):
            filename += '.mp3'
        
        return str(audio_dir / filename)
    
    async def get_available_voices(self, provider: Optional[str] = None) -> List[Dict[str, str]]:
        """
        获取可用的声音列表
        
        Args:
            provider: TTS提供商名称
            
        Returns:
            list: 声音列表
        """
        if not provider:
            provider = config_manager.get('selected_tts_provider', 'edge_tts')
        
        if provider not in self.providers:
            return []
        
        tts_provider = self.providers[provider]
        
        if hasattr(tts_provider, 'get_available_voices'):
            if asyncio.iscoroutinefunction(tts_provider.get_available_voices):
                return await tts_provider.get_available_voices()
            else:
                return tts_provider.get_available_voices()
        
        return []
    
    def get_provider_settings(self, provider: str) -> Dict[str, Any]:
        """
        获取提供商的设置参数
        
        Args:
            provider: TTS提供商名称
            
        Returns:
            dict: 设置参数
        """
        if provider == 'edge_tts':
            return {
                'voice': {
                    'type': 'select',
                    'label': '声音选择',
                    'default': 'zh-CN-XiaoxiaoNeural'
                },
                'rate': {
                    'type': 'select',
                    'label': '语速',
                    'options': ['-50%', '-25%', '+0%', '+25%', '+50%', '+100%'],
                    'default': '+0%'
                },
                'pitch': {
                    'type': 'select', 
                    'label': '音调',
                    'options': ['-50Hz', '-25Hz', '+0Hz', '+25Hz', '+50Hz'],
                    'default': '+0Hz'
                },
                'volume': {
                    'type': 'select',
                    'label': '音量', 
                    'options': ['-50%', '-25%', '+0%', '+25%', '+50%'],
                    'default': '+0%'
                }
            }
        elif provider == 'gtts':
            return {
                'lang': {
                    'type': 'select',
                    'label': '语言',
                    'default': 'zh-cn'
                },
                'slow': {
                    'type': 'checkbox',
                    'label': '慢速播放',
                    'default': False
                }
            }
        
        return {}
    
    def convert_audio_format(self, input_path: str, output_path: str, format: str = 'mp3') -> bool:
        """
        转换音频格式
        
        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            format: 目标格式
            
        Returns:
            bool: 是否成功
        """
        try:
            audio = AudioSegment.from_file(input_path)
            audio.export(output_path, format=format)
            
            self.logger.info(f"音频格式转换成功: {input_path} -> {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"音频格式转换失败: {e}")
            return False
    
    def load_story_text(self, file_path: str) -> str:
        """
        从文件加载故事文本
        
        Args:
            file_path: 故事文件路径
            
        Returns:
            str: 故事文本内容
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
            self.logger.error(f"加载故事文本失败: {e}")
            raise
    
    def validate_text_length(self, text: str, provider: str) -> bool:
        """
        验证文本长度是否符合提供商要求
        
        Args:
            text: 文本内容
            provider: TTS提供商
            
        Returns:
            bool: 是否符合要求
        """
        if provider == 'edge_tts':
            return len(text) <= 10000
        elif provider == 'gtts':
            return len(text) <= 5000
        
        return True