# -*- coding: utf-8 -*-
"""
视频合成器 - 使用FFmpeg合成图片、音频、文字为视频
"""

import os
import json
import asyncio
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple, Callable
from dataclasses import dataclass

import ffmpeg
from PIL import Image, ImageDraw, ImageFont
from pydub import AudioSegment

from ..utils.logger import LoggerMixin
from .config_manager import config_manager


@dataclass
class VideoCompositionRequest:
    """视频合成请求"""
    story_text: str
    audio_path: str
    background_images: List[str]
    output_filename: Optional[str] = None
    
    # 视频设置
    resolution: str = "1080p"
    codec: str = "H.264"
    framerate: int = 30
    
    # 文字样式
    font_family: str = "Microsoft YaHei"
    font_size: int = 32
    font_color: str = "#FFFFFF"
    font_weight: str = "bold"
    text_position: str = "bottom"
    text_position_x: int = 50
    text_position_y: int = 85
    background_color: str = "#00000080"
    background_opacity: float = 0.5  # 背景透明度 0.0-1.0
    background_enabled: bool = True  # 是否启用文字背景
    padding: int = 10
    animation: str = "fade_in"
    animation_duration: float = 1.0
    animation_speed: float = 0.7  # 动画速度倍数（0.2x-2.0x）
    
    # 图片切换设置
    image_transition_duration: float = 5.0
    transition_effect: str = "fade"


@dataclass
class VideoCompositionResult:
    """视频合成结果"""
    video_path: str
    request: VideoCompositionRequest
    generated_at: datetime
    duration: float  # 视频时长（秒）
    file_size: int   # 文件大小（字节）
    success: bool
    error_message: str = ""


class VideoComposer(LoggerMixin):
    """视频合成器"""
    
    def __init__(self):
        """初始化视频合成器"""
        self.temp_dir = None
        self._resolution_map = {
            "1080p": (1920, 1080),
            "4K": (3840, 2160),
            "720p": (1280, 720),
            "480p": (854, 480)
        }
        
        self._codec_map = {
            "H.264": "libx264",
            "H.265": "libx265",
            "VP9": "libvpx-vp9",
            "AV1": "libaom-av1"
        }
    
    async def compose_video(
        self, 
        request: VideoCompositionRequest,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> VideoCompositionResult:
        """
        合成视频
        
        Args:
            request: 合成请求
            progress_callback: 进度回调函数
            
        Returns:
            VideoCompositionResult: 合成结果
        """
        try:
            # 创建临时目录
            self.temp_dir = tempfile.mkdtemp(prefix="video_compose_")
            
            if progress_callback:
                progress_callback(10)
            
            # 验证请求
            self._validate_request(request)
            
            if progress_callback:
                progress_callback(20)
            
            # 获取音频时长
            audio_duration = self._get_audio_duration(request.audio_path)
            
            # 处理背景图片
            processed_images = await self._process_background_images(
                request.background_images, 
                request.resolution
            )
            
            if progress_callback:
                progress_callback(40)
            
            # 创建带文字的图片序列
            text_images = await self._create_text_images(
                request.story_text,
                processed_images,
                audio_duration,
                request
            )
            
            if progress_callback:
                progress_callback(60)
            
            # 生成视频
            output_path = self._generate_output_path(request.output_filename)
            await self._generate_video(
                text_images,
                request.audio_path,
                output_path,
                request,
                audio_duration
            )
            
            if progress_callback:
                progress_callback(90)
            
            # 获取视频信息
            file_size = os.path.getsize(output_path)
            
            result = VideoCompositionResult(
                video_path=output_path,
                request=request,
                generated_at=datetime.now(),
                duration=audio_duration,
                file_size=file_size,
                success=True
            )
            
            if progress_callback:
                progress_callback(100)
            
            self.logger.info(f"视频合成成功: {output_path}, 时长: {audio_duration:.2f}秒")
            return result
            
        except Exception as e:
            self.logger.error(f"视频合成失败: {e}")
            return VideoCompositionResult(
                video_path="",
                request=request,
                generated_at=datetime.now(),
                duration=0.0,
                file_size=0,
                success=False,
                error_message=str(e)
            )
        finally:
            # 清理临时文件
            self._cleanup_temp_files()
    
    def _validate_request(self, request: VideoCompositionRequest) -> None:
        """验证合成请求"""
        if not request.story_text:
            raise ValueError("故事文本不能为空")
        
        if not request.audio_path or not os.path.exists(request.audio_path):
            raise ValueError("音频文件不存在")
        
        if not request.background_images:
            raise ValueError("背景图片列表不能为空")
        
        for img_path in request.background_images:
            if not os.path.exists(img_path):
                raise ValueError(f"背景图片不存在: {img_path}")
        
        if request.resolution not in self._resolution_map:
            raise ValueError(f"不支持的分辨率: {request.resolution}")
        
        if request.codec not in self._codec_map:
            raise ValueError(f"不支持的编码格式: {request.codec}")
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """获取音频时长"""
        try:
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0  # 转换为秒
        except Exception as e:
            self.logger.error(f"获取音频时长失败: {e}")
            raise
    
    async def _process_background_images(
        self, 
        image_paths: List[str], 
        resolution: str
    ) -> List[str]:
        """
        处理背景图片（调整大小、格式转换）
        
        Args:
            image_paths: 图片路径列表
            resolution: 目标分辨率
            
        Returns:
            list: 处理后的图片路径列表
        """
        target_size = self._resolution_map[resolution]
        processed_paths = []
        
        for i, img_path in enumerate(image_paths):
            try:
                # 打开图片
                with Image.open(img_path) as img:
                    # 转换为RGB模式
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # 调整大小（保持比例，居中裁剪）
                    img_resized = self._resize_image_with_padding(img, target_size)
                    
                    # 保存处理后的图片
                    processed_path = os.path.join(self.temp_dir, f"bg_{i:04d}.jpg")
                    img_resized.save(processed_path, "JPEG", quality=95)
                    
                    processed_paths.append(processed_path)
                    
            except Exception as e:
                self.logger.error(f"处理背景图片失败 {img_path}: {e}")
                raise
        
        return processed_paths
    
    def _resize_image_with_padding(self, img: Image.Image, target_size: Tuple[int, int]) -> Image.Image:
        """
        调整图片大小并保持比例
        
        Args:
            img: 源图片
            target_size: 目标尺寸
            
        Returns:
            Image.Image: 调整后的图片
        """
        target_width, target_height = target_size
        img_width, img_height = img.size
        
        # 计算缩放比例
        scale_w = target_width / img_width
        scale_h = target_height / img_height
        scale = max(scale_w, scale_h)  # 使用较大的缩放比例确保填满
        
        # 缩放图片
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        img_scaled = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # 创建目标尺寸的图片
        result = Image.new('RGB', target_size, (0, 0, 0))
        
        # 居中放置
        x = (target_width - new_width) // 2
        y = (target_height - new_height) // 2
        result.paste(img_scaled, (x, y))
        
        return result
    
    async def _create_text_images(
        self,
        story_text: str,
        background_images: List[str],
        total_duration: float,
        request: VideoCompositionRequest
    ) -> List[str]:
        """
        创建带文字的图片序列
        
        Args:
            story_text: 故事文本
            background_images: 背景图片列表
            total_duration: 总时长
            request: 合成请求
            
        Returns:
            list: 带文字的图片路径列表
        """
        text_image_paths = []
        
        # 分割文本（如果需要分段显示）
        text_segments = self._split_text_for_images(story_text, len(background_images))
        
        # 计算总文本长度（用于打字机效果的时间分配）
        total_text_length = sum(len(segment.strip()) for segment in text_segments)
        
        for i, (bg_path, text_segment) in enumerate(zip(background_images, text_segments)):
            try:
                # 打开背景图片
                with Image.open(bg_path) as bg_img:
                    bg_img = bg_img.copy()
                    
                    # 根据动画类型生成不同的图片序列
                    if request.animation == "typewriter" and text_segment.strip():
                        # 打字机效果：逐个字符显示，传递音频时长和总文本长度
                        animation_images = self._create_typewriter_animation(
                            bg_img, text_segment, request, i, total_duration, total_text_length
                        )
                        text_image_paths.extend(animation_images)
                    else:
                        # 普通效果：直接显示全部文字
                        img_with_text = self._add_text_to_image(bg_img, text_segment, request)
                        
                        # 保存带文字的图片
                        output_path = os.path.join(self.temp_dir, f"text_img_{i:04d}.jpg")
                        img_with_text.save(output_path, "JPEG", quality=95)
                        
                        text_image_paths.append(output_path)
                        
            except Exception as e:
                self.logger.error(f"创建文字图片失败: {e}")
                raise
        
        return text_image_paths
    
    def _split_text_for_images(self, text: str, num_images: int) -> List[str]:
        """
        将文本分割为多个段落，对应不同的图片
        
        Args:
            text: 完整文本
            num_images: 图片数量
            
        Returns:
            list: 文本段落列表
        """
        if num_images == 1:
            return [text]
        
        # 按句号分割
        sentences = [s.strip() for s in text.split('。') if s.strip()]
        
        if len(sentences) <= num_images:
            # 句子数少于图片数，每张图片一个句子
            segments = sentences[:]
            # 补齐到图片数量
            while len(segments) < num_images:
                segments.append("")
        else:
            # 句子数多于图片数，平均分配
            sentences_per_image = len(sentences) // num_images
            segments = []
            
            for i in range(num_images):
                start_idx = i * sentences_per_image
                if i == num_images - 1:  # 最后一张图片包含剩余所有句子
                    end_idx = len(sentences)
                else:
                    end_idx = (i + 1) * sentences_per_image
                
                segment_sentences = sentences[start_idx:end_idx]
                segments.append('。'.join(segment_sentences) + ('。' if segment_sentences else ''))
        
        return segments
    
    def _create_typewriter_animation(
        self, 
        bg_img: Image.Image, 
        text: str, 
        request: VideoCompositionRequest, 
        segment_idx: int,
        audio_duration: float,
        total_text_length: int
    ) -> List[str]:
        """
        创建打字机效果的图片序列，根据音频时长自动调整打字速度
        
        Args:
            bg_img: 背景图片
            text: 要显示的文本
            request: 合成请求
            segment_idx: 段落索引
            audio_duration: 音频总时长（秒）
            total_text_length: 总文本长度（用于计算分配的时间）
            
        Returns:
            list: 打字机动画图片路径列表
        """
        animation_paths = []
        text = text.strip()
        
        if not text:
            return animation_paths
        
        # 根据音频时长和文本长度动态计算打字速度
        # 为每个文本段分配相应的时间比例
        text_char_count = len(text)
        if total_text_length > 0:
            # 按字符数比例分配时间，保留最后2秒显示完整文本
            typing_duration = max(0.5, (audio_duration - 2.0) * (text_char_count / total_text_length))
        else:
            typing_duration = max(0.5, audio_duration - 2.0)
        
        # 应用用户设置的动画速度倍数
        # 速度越大，打字时间越短
        adjusted_typing_duration = typing_duration / request.animation_speed
        adjusted_typing_duration = max(0.1, adjusted_typing_duration)  # 至少保改0.1秒
        
        # 计算每个字符显示的时间
        if text_char_count > 0:
            seconds_per_char = adjusted_typing_duration / text_char_count
            frames_per_char = max(1, int(seconds_per_char * 30))  # 30fps
        else:
            seconds_per_char = 0.0
            frames_per_char = 1
        
        # 记录打字机效果的参数，用于调试
        self.logger.info(f"打字机效果参数 - 段落{segment_idx}: 文本长度={text_char_count}, "
                        f"基础时间={typing_duration:.2f}秒, 速度倍数={request.animation_speed:.1f}x, "
                        f"调整后时间={adjusted_typing_duration:.2f}秒, 每字符={seconds_per_char:.3f}秒, "
                        f"每字符帧数={frames_per_char}")
        
        # 逐个字符生成图片
        for char_idx in range(1, len(text) + 1):
            partial_text = text[:char_idx]
            
            # 创建带部分文字的图片
            img_with_text = self._add_text_to_image(bg_img.copy(), partial_text, request)
            
            # 保存图片（生成多个相同的帧来控制显示时间）
            for frame in range(frames_per_char):
                output_path = os.path.join(
                    self.temp_dir, 
                    f"typewriter_{segment_idx:02d}_{char_idx:03d}_{frame:02d}.jpg"
                )
                img_with_text.save(output_path, "JPEG", quality=95)
                animation_paths.append(output_path)
        
        # 最后显示完整文本一段时间（剩余的音频时间）
        final_img = self._add_text_to_image(bg_img.copy(), text, request)
        remaining_time = audio_duration - adjusted_typing_duration
        final_frames = max(30, int(remaining_time * 30))  # 至少1秒
        
        for frame in range(final_frames):
            output_path = os.path.join(
                self.temp_dir, 
                f"typewriter_{segment_idx:02d}_final_{frame:03d}.jpg"
            )
            final_img.save(output_path, "JPEG", quality=95)
            animation_paths.append(output_path)
        
        return animation_paths
    
    def _add_text_to_image(
        self, 
        img: Image.Image, 
        text: str, 
        request: VideoCompositionRequest
    ) -> Image.Image:
        """
        在图片上添加文字
        
        Args:
            img: 背景图片
            text: 要添加的文字
            request: 合成请求
            
        Returns:
            Image.Image: 带文字的图片
        """
        if not text.strip():
            return img
        
        draw = ImageDraw.Draw(img)
        
        # 加载字体
        font = self._get_font(request.font_family, request.font_size)
        
        # 计算文字位置
        img_width, img_height = img.size
        text_bbox = draw.textbbox((0, 0), text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        # 根据位置设置计算坐标
        if request.text_position == "top":
            x = (img_width - text_width) // 2
            y = request.padding
        elif request.text_position == "center":
            x = (img_width - text_width) // 2
            y = (img_height - text_height) // 2
        elif request.text_position == "bottom":
            x = (img_width - text_width) // 2
            y = img_height - text_height - request.padding
        else:  # custom
            x = int(img_width * request.text_position_x / 100) - text_width // 2
            y = int(img_height * request.text_position_y / 100) - text_height // 2
        
        # 绘制文字背景
        if request.background_enabled and request.background_color and request.background_color != "transparent":
            # 解析背景颜色，支持透明度设置
            bg_color = self._parse_background_color(request.background_color, request.background_opacity)
            if bg_color:
                padding = request.padding
                # 创建一个临时图像用于绘制半透明背景
                overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
                overlay_draw = ImageDraw.Draw(overlay)
                
                overlay_draw.rectangle(
                    [x - padding, y - padding, x + text_width + padding, y + text_height + padding],
                    fill=bg_color
                )
                
                # 将背景叠加到原图上
                img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
                draw = ImageDraw.Draw(img)
        
        # 绘制文字
        text_color = self._parse_color(request.font_color)
        draw.text((x, y), text, font=font, fill=text_color)
        
        return img
    
    def _get_system_fonts(self) -> List[str]:
        """
        获取系统中支持中文的字体路径列表
        
        Returns:
            List[str]: 字体路径列表
        """
        import platform
        
        system = platform.system()
        
        if system == "Darwin":  # macOS
            return [
                "/System/Library/Fonts/PingFang.ttc",  # 苹方字体
                "/System/Library/Fonts/Hiragino Sans GB.ttc",  # 冬青黑体
                "/System/Library/Fonts/STHeiti Light.ttc",  # 华文黑体
                "/System/Library/Fonts/Arial Unicode MS.ttf",  # Arial Unicode
                "/System/Library/Fonts/Helvetica.ttc",  # Helvetica
                "/Library/Fonts/Arial Unicode MS.ttf",  # 用户安装的Arial Unicode
            ]
        elif system == "Windows":  # Windows
            return [
                "C:/Windows/Fonts/msyh.ttc",  # 微软雅黑
                "C:/Windows/Fonts/msyhbd.ttc",  # 微软雅黑粗体
                "C:/Windows/Fonts/simhei.ttf",  # 黑体
                "C:/Windows/Fonts/simsun.ttf",  # 宋体
                "C:/Windows/Fonts/simkai.ttf",  # 楷体
                "C:/Windows/Fonts/arial.ttf",  # Arial
                "C:/Windows/Fonts/calibri.ttf",  # Calibri
            ]
        else:  # Linux
            return [
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",  # 文泉驿微米黑
                "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",  # 文泉驿正黑
                "/usr/share/fonts/truetype/arphic/uming.ttc",  # AR PL UMing
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # DejaVu Sans
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",  # Liberation Sans
                "/usr/share/fonts/TTF/DejaVuSans.ttf",  # Arch Linux路径
                "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",  # Noto CJK
            ]
    
    def _get_font(self, font_family: str, font_size: int) -> ImageFont.ImageFont:
        """
        获取字体对象，优先支持中文字体，根据系统自动选择
        
        Args:
            font_family: 字体名称（将被忽略，自动选择系统字体）
            font_size: 字体大小
            
        Returns:
            ImageFont.ImageFont: 字体对象
        """
        try:
            # 获取系统字体列表
            system_fonts = self._get_system_fonts()
            
            # 尝试加载系统中文字体
            for font_path in system_fonts:
                if os.path.exists(font_path):
                    try:
                        font = ImageFont.truetype(font_path, font_size)
                        self.logger.info(f"成功加载字体: {font_path}")
                        return font
                    except Exception as e:
                        self.logger.warning(f"字体加载失败 {font_path}: {e}")
                        continue
            
            # 如果所有系统字体都无法加载，尝试使用用户指定的字体名称
            if font_family and font_family != "Microsoft YaHei":
                try:
                    font = ImageFont.truetype(font_family, font_size)
                    self.logger.info(f"使用用户指定字体: {font_family}")
                    return font
                except Exception:
                    pass
            
            # 最后使用默认字体
            self.logger.warning("未找到合适的中文字体，使用默认字体")
            return ImageFont.load_default()
            
        except Exception as e:
            self.logger.error(f"字体加载异常: {e}")
            return ImageFont.load_default()
    
    def _parse_background_color(self, color_str: str, opacity: float) -> Optional[Tuple[int, int, int, int]]:
        """
        解析背景颜色字符串，支持透明度设置
        
        Args:
            color_str: 颜色字符串（如 #FFFFFF, #000000）
            opacity: 透明度 0.0-1.0
            
        Returns:
            tuple: RGBA颜色元组
        """
        try:
            if color_str.startswith('#'):
                color_str = color_str[1:]
            
            if len(color_str) >= 6:  # RGB或RGBA
                r = int(color_str[0:2], 16)
                g = int(color_str[2:4], 16)
                b = int(color_str[4:6], 16)
                
                # 如果有alpha通道，使用它；否则使用提供的opacity
                if len(color_str) == 8:
                    a = int(color_str[6:8], 16)
                else:
                    a = int(255 * max(0.0, min(1.0, opacity)))
                
                return (r, g, b, a)
                
        except ValueError:
            pass
        
        return None
    
    def _parse_color(self, color_str: str) -> Optional[Tuple[int, int, int, int]]:
        """
        解析颜色字符串
        
        Args:
            color_str: 颜色字符串（如 #FFFFFF, #FFFFFF80）
            
        Returns:
            tuple: RGBA颜色元组
        """
        try:
            if color_str.startswith('#'):
                color_str = color_str[1:]
            
            if len(color_str) == 6:  # RGB
                r = int(color_str[0:2], 16)
                g = int(color_str[2:4], 16)
                b = int(color_str[4:6], 16)
                return (r, g, b, 255)
            elif len(color_str) == 8:  # RGBA
                r = int(color_str[0:2], 16)
                g = int(color_str[2:4], 16)
                b = int(color_str[4:6], 16)
                a = int(color_str[6:8], 16)
                return (r, g, b, a)
            
        except ValueError:
            pass
        
        return None
    
    async def _generate_video(
        self,
        image_paths: List[str],
        audio_path: str,
        output_path: str,
        request: VideoCompositionRequest,
        duration: float
    ) -> None:
        """
        使用FFmpeg生成视频，支持动画帧序列
        
        Args:
            image_paths: 图片路径列表
            audio_path: 音频路径
            output_path: 输出视频路径
            request: 合成请求
            duration: 总时长
        """
        try:
            # 如果是动画效果（有很多帧），使用不同的处理方式
            if request.animation == "typewriter" and len(image_paths) > 10:
                # 打字机效果：将所有帧作为视频序列
                # 创建临时文件列表
                filelist_path = os.path.join(self.temp_dir, "filelist.txt")
                with open(filelist_path, 'w', encoding='utf-8') as f:
                    for img_path in image_paths:
                        # FFmpeg需要每个文件显示的时间
                        f.write(f"file '{img_path}'\n")
                        f.write(f"duration {1/30}\n")  # 每帧显示1/30秒
                    # 最后一帧需要特殊处理
                    if image_paths:
                        f.write(f"file '{image_paths[-1]}'\n")
                
                # 使用concat demuxer创建视频
                video_input = ffmpeg.input(filelist_path, format='concat', safe=0)
                video_stream = video_input  # 直接使用video_input，不访问.video属性
            else:
                # 原有逻辑：静态图片或少量帧
                if len(image_paths) == 1:
                    image_duration = duration
                else:
                    image_duration = request.image_transition_duration
                
                # 创建图片序列
                image_inputs = []
                for i, img_path in enumerate(image_paths):
                    # 计算此图片的显示时长
                    if i == len(image_paths) - 1:  # 最后一张图片
                        remaining_duration = duration - i * image_duration
                        current_duration = max(remaining_duration, 1.0)
                    else:
                        current_duration = image_duration
                    
                    # 添加图片输入
                    image_input = ffmpeg.input(img_path, t=current_duration, framerate=1/current_duration)
                    image_inputs.append(image_input)
                
                # 如果有多张图片，需要连接它们
                if len(image_inputs) > 1:
                    video_stream = ffmpeg.concat(*image_inputs, v=1, a=0)
                else:
                    video_stream = image_inputs[0]
            
            # 设置视频参数
            codec = self._codec_map[request.codec]
            resolution = self._resolution_map[request.resolution]
            
            # 根据video_stream的类型正确访问视频流
            if request.animation == "typewriter" and len(image_paths) > 10:
                # 对于concat demuxer，直接使用filter
                video_stream = video_stream.filter('scale', resolution[0], resolution[1])
            else:
                # 对于普通图片序列，需要访问.video属性
                video_stream = video_stream.video.filter('scale', resolution[0], resolution[1])
            
            video_stream = video_stream.filter('fps', fps=request.framerate)
            
            # 加载音频
            audio_stream = ffmpeg.input(audio_path).audio
            
            # 合并视频和音频
            output_stream = ffmpeg.output(
                video_stream, 
                audio_stream,
                output_path,
                vcodec=codec,
                acodec='aac',
                t=duration,
                **{'b:v': '5000k', 'b:a': '128k'}  # 设置比特率
            )
            
            # 执行FFmpeg命令
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: ffmpeg.run(output_stream, overwrite_output=True, quiet=True)
            )
            
        except Exception as e:
            self.logger.error(f"FFmpeg视频生成失败: {e}")
            raise
    
    def _generate_output_path(self, filename: Optional[str] = None) -> str:
        """生成输出文件路径"""
        videos_dir = Path(config_manager.get("file_paths.videos_dir", "src/data/videos"))
        videos_dir.mkdir(parents=True, exist_ok=True)
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"video_{timestamp}.mp4"
        
        if not filename.endswith('.mp4'):
            filename += '.mp4'
        
        return str(videos_dir / filename)
    
    def _cleanup_temp_files(self) -> None:
        """清理临时文件"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                import shutil
                shutil.rmtree(self.temp_dir)
                self.logger.info(f"清理临时文件: {self.temp_dir}")
            except Exception as e:
                self.logger.warning(f"清理临时文件失败: {e}")
    
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """
        获取视频信息
        
        Args:
            video_path: 视频文件路径
            
        Returns:
            dict: 视频信息
        """
        try:
            probe = ffmpeg.probe(video_path)
            video_stream = next(stream for stream in probe['streams'] if stream['codec_type'] == 'video')
            audio_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'audio'), None)
            
            info = {
                'duration': float(probe['format']['duration']),
                'size': int(probe['format']['size']),
                'width': int(video_stream['width']),
                'height': int(video_stream['height']),
                'fps': eval(video_stream['r_frame_rate']),
                'video_codec': video_stream['codec_name'],
                'audio_codec': audio_stream['codec_name'] if audio_stream else None,
                'bitrate': int(probe['format']['bit_rate'])
            }
            
            return info
            
        except Exception as e:
            self.logger.error(f"获取视频信息失败: {e}")
            return {}
    
    def validate_image_resolution(self, image_paths: List[str], target_resolution: str) -> Dict[str, Any]:
        """
        验证图片分辨率是否符合要求
        
        Args:
            image_paths: 图片路径列表
            target_resolution: 目标分辨率
            
        Returns:
            dict: 验证结果
        """
        target_width, target_height = self._resolution_map[target_resolution]
        results = {
            'valid': True,
            'warnings': [],
            'recommendations': []
        }
        
        for img_path in image_paths:
            try:
                with Image.open(img_path) as img:
                    img_width, img_height = img.size
                    
                    # 检查分辨率
                    if img_width < target_width or img_height < target_height:
                        results['warnings'].append(
                            f"图片 {os.path.basename(img_path)} 分辨率过低 "
                            f"({img_width}x{img_height})，可能影响视频质量"
                        )
                    
                    # 提供建议
                    if target_resolution == "4K":
                        if img_width < 3840 or img_height < 2160:
                            results['recommendations'].append(
                                f"对于4K视频，建议图片分辨率至少为3840x2160"
                            )
                    elif target_resolution == "1080p":
                        if img_width < 1920 or img_height < 1080:
                            results['recommendations'].append(
                                f"对于1080p视频，建议图片分辨率至少为1920x1080"
                            )
                            
            except Exception as e:
                results['warnings'].append(f"无法读取图片 {img_path}: {e}")
                results['valid'] = False
        
        return results