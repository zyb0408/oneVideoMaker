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
    line_spacing: int = 20  # 行间距，默认20像素
    
    # 字幕显示区域设置（百分比）
    subtitle_area_top: int = 20    # 字幕区域顶部位置（距离视频顶部的百分比）
    subtitle_area_bottom: int = 80  # 字幕区域底部位置（距离视频顶部的百分比）
    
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
        self.temp_dir: Optional[str] = None
        # 字体缓存，避免重复加载
        self._font_cache = {}
        self._loaded_font_path = None  # 记录已加载的字体路径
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
                    if self.temp_dir is None:
                        raise RuntimeError("临时目录未初始化")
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
                    elif request.animation == "scroll" and text_segment.strip():
                        # 滚动字幕效果：生成滚动动画序列
                        animation_images = self._create_scrolling_animation(
                            bg_img, text_segment, request, i, total_duration, total_text_length
                        )
                        text_image_paths.extend(animation_images)
                    else:
                        # 普通效果：直接显示全部文字
                        img_with_text = self._add_text_to_image(bg_img, text_segment, request)
                        
                        # 保存带文字的图片
                        if self.temp_dir is None:
                            raise RuntimeError("临时目录未初始化")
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
        改进的分割逻辑，确保长文本不会被省略
        
        Args:
            text: 完整文本
            num_images: 图片数量
            
        Returns:
            list: 文本段落列表
        """
        if num_images == 1:
            return [text]
        
        # 多级分割策略：句号 -> 感叹号 -> 问号 -> 逗号 -> 按字符数
        separators = ['。', '！', '？', '，']
        
        # 首先尝试按句号分割
        sentences = [s.strip() for s in text.split('。') if s.strip()]
        
        # 如果句号分割的段落太少，尝试其他分隔符
        if len(sentences) < num_images:
            for sep in separators[1:]:
                temp_sentences = []
                for sentence in sentences:
                    temp_sentences.extend([s.strip() for s in sentence.split(sep) if s.strip()])
                if len(temp_sentences) >= num_images:
                    sentences = temp_sentences
                    break
        
        # 如果分割后的段落仍然不够，按字符数均匀分割
        if len(sentences) < num_images:
            char_count = len(text)
            chars_per_segment = max(1, char_count // num_images)
            sentences = []
            
            for i in range(num_images):
                start = i * chars_per_segment
                end = start + chars_per_segment if i < num_images - 1 else char_count
                segment = text[start:end].strip()
                if segment:
                    sentences.append(segment)
        
        # 分配文本到图片
        if len(sentences) <= num_images:
            # 句子数少于或等于图片数
            segments = sentences[:]
            # 如果句子数少于图片数，用空字符串补齐
            while len(segments) < num_images:
                segments.append("")
        else:
            # 句子数多于图片数，智能合并
            segments = []
            sentences_per_image = len(sentences) // num_images
            extra_sentences = len(sentences) % num_images
            
            start_idx = 0
            for i in range(num_images):
                # 计算当前图片应该包含的句子数（前面的图片可能多分配一个句子）
                current_count = sentences_per_image + (1 if i < extra_sentences else 0)
                end_idx = start_idx + current_count
                
                segment_sentences = sentences[start_idx:end_idx]
                
                # 智能连接句子
                if segment_sentences:
                    # 检查原分隔符并智能连接
                    if all('。' in s or s.endswith('。') for s in segment_sentences if s):
                        segments.append('。'.join(segment_sentences).rstrip('。') + '。')
                    else:
                        segments.append(''.join(segment_sentences))
                else:
                    segments.append("")
                
                start_idx = end_idx
        
        # 记录分割结果用于调试
        self.logger.info(f"文本分割结果: 原文长度={len(text)}, 图片数={num_images}, 分段数={len(segments)}")
        for i, segment in enumerate(segments):
            self.logger.info(f"段落{i}: {len(segment)}字符 - {segment[:50]}{'...' if len(segment) > 50 else ''}")
        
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
                if self.temp_dir is None:
                    raise RuntimeError("临时目录未初始化")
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
            if self.temp_dir is None:
                raise RuntimeError("临时目录未初始化")
            output_path = os.path.join(
                self.temp_dir, 
                f"typewriter_{segment_idx:02d}_final_{frame:03d}.jpg"
            )
            final_img.save(output_path, "JPEG", quality=95)
            animation_paths.append(output_path)
        
        return animation_paths
    
    def _create_scrolling_animation(
        self, 
        bg_img: Image.Image, 
        text: str, 
        request: VideoCompositionRequest, 
        segment_idx: int,
        audio_duration: float,
        total_text_length: int
    ) -> List[str]:
        """
        创建滚动字幕效果的图片序列
        
        Args:
            bg_img: 背景图片
            text: 要显示的文本
            request: 合成请求
            segment_idx: 段落索引
            audio_duration: 音频总时长（秒）
            total_text_length: 总文本长度
            
        Returns:
            list: 滚动动画图片路径列表
        """
        animation_paths = []
        text = text.strip()
        
        if not text:
            return animation_paths
        
        # 获取字体和文本尺寸
        font = self._get_font(request.font_family, request.font_size)
        wrapped_lines = self._wrap_text(text, font, bg_img.width - 2 * request.padding)
        
        # 计算行高（正确的行间距）
        base_line_height = font.getbbox('A')[3] - font.getbbox('A')[1]
        # 总文本高度 = 所有文字高度 + 所有行间距
        total_text_height = len(wrapped_lines) * base_line_height + (len(wrapped_lines) - 1) * request.line_spacing if len(wrapped_lines) > 1 else base_line_height
        
        # 计算字幕区域
        img_height = bg_img.height
        subtitle_top = int(img_height * request.subtitle_area_top / 100)
        subtitle_bottom = int(img_height * request.subtitle_area_bottom / 100)
        subtitle_height = subtitle_bottom - subtitle_top
        
        if subtitle_height <= 0 or total_text_height <= 0:
            return animation_paths
        
        # 计算滚动参数
        text_char_count = len(text)
        if total_text_length > 0:
            # 按字符数比例分配时间
            scroll_duration = max(2.0, audio_duration * (text_char_count / total_text_length))
        else:
            scroll_duration = max(2.0, audio_duration)
        
        # 应用用户设置的动画速度倍数
        adjusted_scroll_duration = scroll_duration / request.animation_speed
        adjusted_scroll_duration = max(1.0, adjusted_scroll_duration)  # 至少播放1秒
        
        # 计算帧数和滚动距离
        fps = 30
        total_frames = int(adjusted_scroll_duration * fps)
        
        # 滚动距离计算：确保所有文字都能完整显示
        # 开始：最后一行文字刚好从字幕区域底部开始进入（scroll_offset=0）
        # 结束：第一行文字完全滚出字幕区域顶部（scroll_offset=total_text_height+subtitle_height）
        scroll_start_offset = 0
        scroll_end_offset = total_text_height + subtitle_height
        scroll_distance = scroll_end_offset - scroll_start_offset
        
        self.logger.info(f"滚动字幕参数 - 段落{segment_idx}: 文本行数={len(wrapped_lines)}, "
                        f"滚动时间={adjusted_scroll_duration:.2f}秒, 总帧数={total_frames}, "
                        f"字幕区域高度={subtitle_height}, 滚动距离={scroll_distance}")
        
        # 生成滚动帧
        for frame_idx in range(total_frames):
            # 计算当前帧的滚动偏移
            progress = frame_idx / max(1, total_frames - 1)  # 0.0 到 1.0
            current_offset = scroll_start_offset + progress * scroll_distance
            
            # 创建当前帧的图片
            frame_img = bg_img.copy()
            self._draw_scrolling_text(
                frame_img, wrapped_lines, font, request, 
                bg_img.width - 2 * request.padding, subtitle_height, 
                int(current_offset)
            )
            
            # 保存帧图片
            if self.temp_dir is None:
                raise RuntimeError("临时目录未初始化")
            output_path = os.path.join(
                self.temp_dir, 
                f"scroll_{segment_idx:02d}_{frame_idx:04d}.jpg"
            )
            frame_img.save(output_path, "JPEG", quality=95)
            animation_paths.append(output_path)
        
        return animation_paths
    
    def _add_text_to_image(
        self, 
        img: Image.Image, 
        text: str, 
        request: VideoCompositionRequest
    ) -> Image.Image:
        """
        在图片上添加文字，支持自动换行和滚动显示
        
        Args:
            img: 背景图片
            text: 要添加的文字
            request: 合成请求
            
        Returns:
            Image.Image: 带文字的图片
        """
        if not text.strip():
            return img
        
        # 加载字体
        font = self._get_font(request.font_family, request.font_size)
        
        # 获取图片尺寸
        img_width, img_height = img.size
        
        # 如果是打字机效果，使用字幕区域限制
        if request.animation == "typewriter":
            return self._add_typewriter_text_to_image(img, text, request, font)
        
        # 其他情况使用原有逻辑
        # 计算可用文本区域（考虑内边距）
        text_area_width = img_width - 2 * request.padding
        text_area_height = img_height - 2 * request.padding
        
        # 将文本按宽度进行换行处理
        wrapped_lines = self._wrap_text(text, font, text_area_width)
        
        # 计算所有文本的总高度
        line_height = font.getbbox('A')[3] - font.getbbox('A')[1] + 5  # 加上行间距
        total_text_height = len(wrapped_lines) * line_height
        
        # 决定文本显示策略
        if total_text_height <= text_area_height:
            # 文本能完全显示在屏幕内，使用正常定位
            self._draw_static_text(img, wrapped_lines, font, request, text_area_width, text_area_height)
        else:
            # 文本过长，使用滚动显示或缩放字体
            if request.animation == "scroll" or total_text_height > text_area_height * 2:
                # 使用滚动显示
                self._draw_scrolling_text(img, wrapped_lines, font, request, text_area_width, text_area_height)
            else:
                # 尝试缩小字体
                self._draw_auto_scaled_text(img, text, request, text_area_width, text_area_height)
        
        return img
    
    def _add_typewriter_text_to_image(
        self, 
        img: Image.Image, 
        text: str, 
        request: VideoCompositionRequest,
        font
    ) -> Image.Image:
        """
        为打字机效果添加文字，在指定区域内显示和滚动
        
        Args:
            img: 背景图片
            text: 要添加的文字
            request: 合成请求
            font: 字体对象
            
        Returns:
            Image.Image: 带文字的图片
        """
        if not text.strip():
            return img
        
        # 获取图片尺寸
        img_width, img_height = img.size
        
        # 计算字幕显示区域
        subtitle_top = int(img_height * request.subtitle_area_top / 100)
        subtitle_bottom = int(img_height * request.subtitle_area_bottom / 100)
        subtitle_height = subtitle_bottom - subtitle_top
        
        if subtitle_height <= 0:
            return img
        
        # 计算可用文本区域宽度（考虑内边距）
        text_area_width = img_width - 2 * request.padding
        
        # 将文本按宽度进行换行处理
        wrapped_lines = self._wrap_text(text, font, text_area_width)
        
        # 计算所有文本的总高度（正确的行间距）
        base_line_height = font.getbbox('A')[3] - font.getbbox('A')[1]
        total_text_height = len(wrapped_lines) * base_line_height + (len(wrapped_lines) - 1) * request.line_spacing if len(wrapped_lines) > 1 else base_line_height
        
        # 决定文本显示策略
        if total_text_height <= subtitle_height:
            # 文本能完全显示在字幕区域内，使用静态显示
            self._draw_typewriter_static_text(img, wrapped_lines, font, request, subtitle_top, subtitle_height)
        else:
            # 文本过长，使用打字机滚动显示（保持字体大小，仅显示最后几行）
            self._draw_typewriter_scrolling_text(img, wrapped_lines, font, request, subtitle_top, subtitle_height, total_text_height)
        
        return img
    
    def _draw_typewriter_static_text(
        self, 
        img: Image.Image, 
        lines: List[str], 
        font, 
        request: VideoCompositionRequest,
        subtitle_top: int,
        subtitle_height: int
    ):
        """
        在字幕区域内绘制静态文本（适用于打字机效果）
        
        Args:
            img: 图片对象
            lines: 文字行列表
            font: 字体对象
            request: 视频合成请求
            subtitle_top: 字幕区域顶部位置
            subtitle_height: 字幕区域高度
        """
        # 创建字幕区域的遮罩
        subtitle_mask = Image.new('RGBA', (img.width, subtitle_height), (0, 0, 0, 0))
        subtitle_draw = ImageDraw.Draw(subtitle_mask)
        
        # 正确的行间距实现：行间距是行与行之间的纯空白区域
        base_line_height = font.getbbox('A')[3] - font.getbbox('A')[1]
        # 总文本高度 = 所有文字高度 + 所有行间距
        # 行间距只存在于行与行之间，所以是 (行数-1) * 行间距
        total_text_height = len(lines) * base_line_height + (len(lines) - 1) * request.line_spacing if len(lines) > 1 else base_line_height
        
        
        # 在字幕区域内居中显示
        start_y = (subtitle_height - total_text_height) // 2
        
        # 绘制每一行
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            
            # 正确的行间距计算Y坐标
            # Y坐标 = 起始位置 + 行索引 * 文字高度 + 之前所有行间距
            y = start_y + i * base_line_height + i * request.line_spacing
            
            # 确保在字幕区域内
            if y >= 0 and y + base_line_height <= subtitle_height:
                # 计算 X 坐标（水平居中）
                bbox = font.getbbox(line)
                line_width = bbox[2] - bbox[0]
                x = (img.width - line_width) // 2
                
                # 绘制文字背景（如果启用）
                if request.background_enabled and request.background_color and request.background_color != "transparent":
                    self._draw_text_background_on_canvas(subtitle_mask, x, y, line_width, base_line_height, request)
                
                # 绘制文字
                text_color = self._parse_color(request.font_color)
                subtitle_draw.text((x, y), line, font=font, fill=text_color)
        
        # 将字幕区域粘贴到原图的指定位置
        img.paste(subtitle_mask, (0, subtitle_top), subtitle_mask)
    
    def _draw_typewriter_scrolling_text(
        self, 
        img: Image.Image, 
        lines: List[str], 
        font, 
        request: VideoCompositionRequest,
        subtitle_top: int,
        subtitle_height: int,
        total_text_height: int
    ):
        """
        为打字机效果绘制滚动文本（保持字体大小，智能显示最后几行）
        
        Args:
            img: 图片对象
            lines: 文字行列表
            font: 字体对象
            request: 视频合成请求
            subtitle_top: 字幕区域顶部位置
            subtitle_height: 字幕区域高度
            total_text_height: 总文本高度
        """
        # 创建字幕区域的遮罩
        subtitle_mask = Image.new('RGBA', (img.width, subtitle_height), (0, 0, 0, 0))
        subtitle_draw = ImageDraw.Draw(subtitle_mask)
        
        # 正确的行间距实现：行间距是行与行之间的纯空白区域
        base_line_height = font.getbbox('A')[3] - font.getbbox('A')[1]
        # 每行占用的实际高度（包括行间距）
        line_height_with_spacing = base_line_height + request.line_spacing
        
        # 计算能显示的最大行数
        # 最后一行不需要行间距，所以计算是：(n-1) * 完整行高 + 1 * 文字高
        max_visible_lines = 1
        remaining_height = subtitle_height - base_line_height
        if remaining_height > 0:
            max_visible_lines += remaining_height // line_height_with_spacing
        
        # 如果所有文本都能显示，则不需要滚动
        if len(lines) <= max_visible_lines:
            # 直接在区域内居中显示所有文本
            # 正确的行间距计算总高度
            actual_text_height = len(lines) * base_line_height + (len(lines) - 1) * request.line_spacing if len(lines) > 1 else base_line_height
            start_y = (subtitle_height - actual_text_height) // 2
            
            for i, line in enumerate(lines):
                if not line.strip():
                    continue
                
                # 正确的行间距计算Y坐标
                y = start_y + i * base_line_height + i * request.line_spacing
                
                # 计算 X 坐标（水平居中）
                bbox = font.getbbox(line)
                line_width = bbox[2] - bbox[0]
                x = (img.width - line_width) // 2
                
                # 绘制文字背景（如果启用）
                if request.background_enabled and request.background_color and request.background_color != "transparent":
                    self._draw_text_background_on_canvas(subtitle_mask, x, y, line_width, base_line_height, request)
                
                # 绘制文字
                text_color = self._parse_color(request.font_color)
                subtitle_draw.text((x, y), line, font=font, fill=text_color)
        else:
            # 文本过长，显示最后几行（最新的文本）
            # 计算显示范围：从最后一行往前数 max_visible_lines 行
            start_line_idx = max(0, len(lines) - max_visible_lines)
            visible_lines = lines[start_line_idx:]
            
            # 在字幕区域内从顶部开始显示
            for i, line in enumerate(visible_lines):
                if not line.strip():
                    continue
                
                # 正确的行间距计算Y坐标
                y = i * base_line_height + i * request.line_spacing
                
                # 确保在字幕区域内
                if y + base_line_height <= subtitle_height:
                    # 计算 X 坐标（水平居中）
                    bbox = font.getbbox(line)
                    line_width = bbox[2] - bbox[0]
                    x = (img.width - line_width) // 2
                    
                    # 绘制文字背景（如果启用）
                    if request.background_enabled and request.background_color and request.background_color != "transparent":
                        self._draw_text_background_on_canvas(subtitle_mask, x, y, line_width, base_line_height, request)
                    
                    # 绘制文字
                    text_color = self._parse_color(request.font_color)
                    subtitle_draw.text((x, y), line, font=font, fill=text_color)
        
        # 将字幕区域粘贴到原图的指定位置
        img.paste(subtitle_mask, (0, subtitle_top), subtitle_mask)
    
    def _wrap_text(self, text: str, font, max_width: int) -> List[str]:
        """
        将文本按指定宽度进行换行
        
        Args:
            text: 要换行的文本
            font: 字体对象
            max_width: 最大宽度
            
        Returns:
            List[str]: 换行后的文本列表
        """
        lines = []
        
        # 先按换行符分割
        paragraphs = text.split('\n')
        
        for paragraph in paragraphs:
            if not paragraph.strip():
                lines.append('')
                continue
            
            # 对每个段落进行换行处理
            words = paragraph
            current_line = ''
            
            for char in words:
                test_line = current_line + char
                bbox = font.getbbox(test_line)
                text_width = bbox[2] - bbox[0]
                
                if text_width <= max_width:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                        current_line = char
                    else:
                        # 单个字符就超宽了，强制添加
                        lines.append(char)
                        current_line = ''
            
            if current_line:
                lines.append(current_line)
        
        return lines
    
    def _draw_static_text(
        self, 
        img: Image.Image, 
        lines: List[str], 
        font, 
        request: VideoCompositionRequest,
        text_area_width: int,
        text_area_height: int
    ):
        """
        绘制静态文本（正常定位）
        """
        draw = ImageDraw.Draw(img)
        # 使用正确的行间距
        base_line_height = font.getbbox('A')[3] - font.getbbox('A')[1]
        # 总文本高度 = 所有文字高度 + 所有行间距
        total_text_height = len(lines) * base_line_height + (len(lines) - 1) * request.line_spacing if len(lines) > 1 else base_line_height
        
        # 计算起始 Y 坐标
        if request.text_position == "top":
            start_y = request.padding
        elif request.text_position == "center":
            start_y = (img.height - total_text_height) // 2
        elif request.text_position == "bottom":
            start_y = img.height - total_text_height - request.padding
        else:  # custom
            start_y = int(img.height * request.text_position_y / 100) - total_text_height // 2
        
        # 绘制每一行
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            
            # 正确的行间距计算Y坐标
            y = start_y + i * base_line_height + i * request.line_spacing
            
            # 计算 X 坐标（水平居中）
            bbox = font.getbbox(line)
            line_width = bbox[2] - bbox[0]
            x = (img.width - line_width) // 2
            
            # 绘制文字背景
            if request.background_enabled and request.background_color and request.background_color != "transparent":
                self._draw_text_background(img, x, y, line_width, base_line_height, request)
            
            # 绘制文字
            text_color = self._parse_color(request.font_color)
            draw.text((x, y), line, font=font, fill=text_color)
    
    def _draw_scrolling_text(
        self, 
        img: Image.Image, 
        lines: List[str], 
        font, 
        request: VideoCompositionRequest,
        text_area_width: int,
        text_area_height: int,
        scroll_offset: int = 0
    ):
        """
        绘制滚动文本，支持滚动偏移和字幕区域控制
        
        Args:
            img: 图片对象
            lines: 文字行列表
            font: 字体对象
            request: 视频合成请求
            text_area_width: 文本区域宽度
            text_area_height: 文本区域高度
            scroll_offset: 滚动偏移（像素，正值表示向上滚动）
        """
        # 使用正确的行间距
        base_line_height = font.getbbox('A')[3] - font.getbbox('A')[1]
        
        # 计算字幕显示区域（确保只在指定区域显示）
        img_height = img.height
        subtitle_top = int(img_height * request.subtitle_area_top / 100)
        subtitle_bottom = int(img_height * request.subtitle_area_bottom / 100)
        subtitle_height = subtitle_bottom - subtitle_top
        
        if subtitle_height <= 0:
            return
        
        # 创建字幕区域的遮罩（只在指定区域绘制文字）
        subtitle_mask = Image.new('RGBA', (img.width, subtitle_height), (0, 0, 0, 0))
        subtitle_draw = ImageDraw.Draw(subtitle_mask)
        
        # 计算文字开始位置：从字幕区域底部开始向上滚动
        # scroll_offset=0时，第一行文字应该刚好从字幕区域底部进入
        text_bottom_y = subtitle_height - scroll_offset
        
        # 绘制所有文字行（从最后一行开始，向上排列）
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            
            # 计算当前行的Y坐标（正确的行间距）
            line_index_from_bottom = len(lines) - 1 - i
            y = text_bottom_y - (line_index_from_bottom + 1) * base_line_height - line_index_from_bottom * request.line_spacing
            
            # 只绘制在字幕区域内的文字
            if y + base_line_height > 0 and y < subtitle_height:
                # 计算 X 坐标（水平居中）
                bbox = font.getbbox(line)
                line_width = bbox[2] - bbox[0]
                x = (img.width - line_width) // 2
                
                # 绘制文字背景（如果启用）
                if request.background_enabled and request.background_color and request.background_color != "transparent":
                    self._draw_text_background_on_canvas(subtitle_mask, x, y, line_width, base_line_height, request)
                
                # 绘制文字
                text_color = self._parse_color(request.font_color)
                subtitle_draw.text((x, y), line, font=font, fill=text_color)
        
        # 将字幕区域粘贴到原图的指定位置
        img.paste(subtitle_mask, (0, subtitle_top), subtitle_mask)
    
    def _draw_auto_scaled_text(
        self, 
        img: Image.Image, 
        text: str, 
        request: VideoCompositionRequest,
        text_area_width: int,
        text_area_height: int
    ):
        """
        自动缩放字体以适应文本内容
        """
        # 从当前字体大小开始逐渐减小
        min_font_size = max(12, request.font_size // 3)  # 最小字体大小
        
        for test_size in range(request.font_size, min_font_size - 1, -2):
            test_font = self._get_font(request.font_family, test_size)
            wrapped_lines = self._wrap_text(text, test_font, text_area_width)
            
            # 使用正确的行间距
            base_line_height = test_font.getbbox('A')[3] - test_font.getbbox('A')[1]
            total_height = len(wrapped_lines) * base_line_height + (len(wrapped_lines) - 1) * request.line_spacing if len(wrapped_lines) > 1 else base_line_height
            
            if total_height <= text_area_height:
                # 找到合适的字体大小
                self._draw_static_text(img, wrapped_lines, test_font, request, text_area_width, text_area_height)
                self.logger.info(f"自动缩放字体: {request.font_size} -> {test_size}")
                return
        
        # 如果最小字体仍然放不下，使用滚动显示
        font = self._get_font(request.font_family, min_font_size)
        wrapped_lines = self._wrap_text(text, font, text_area_width)
        self._draw_scrolling_text(img, wrapped_lines, font, request, text_area_width, text_area_height)
        self.logger.warning(f"文本过长，使用最小字体{min_font_size}和滚动显示")
    
    def _draw_text_background(
        self, 
        img: Image.Image, 
        x: int, 
        y: int, 
        width: int, 
        height: int, 
        request: VideoCompositionRequest
    ):
        """
        绘制文字背景
        """
        bg_color = self._parse_background_color(request.background_color, request.background_opacity)
        if bg_color:
            padding = request.padding // 2  # 使用较小的内边距
            # 创建一个临时图像用于绘制半透明背景
            overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
            overlay_draw = ImageDraw.Draw(overlay)
            
            overlay_draw.rectangle(
                [x - padding, y - padding, x + width + padding, y + height + padding],
                fill=bg_color
            )
            
            # 将背景叠加到原图上
            img_rgba = img.convert('RGBA')
            img_rgba = Image.alpha_composite(img_rgba, overlay)
            img.paste(img_rgba.convert('RGB'))
    
    def _draw_text_background_on_canvas(
        self, 
        canvas: Image.Image, 
        x: int, 
        y: int, 
        width: int, 
        height: int, 
        request: VideoCompositionRequest
    ):
        """
        在指定画布上绘制文字背景
        """
        bg_color = self._parse_background_color(request.background_color, request.background_opacity)
        if bg_color:
            padding = request.padding // 2  # 使用较小的内边距
            canvas_draw = ImageDraw.Draw(canvas)
            
            canvas_draw.rectangle(
                [x - padding, y - padding, x + width + padding, y + height + padding],
                fill=bg_color
            )
    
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
    
    def _get_font(self, font_family: str, font_size: int):
        """
        获取字体对象，优先支持中文字体，根据系统自动选择
        
        Args:
            font_family: 字体名称（将被忽略，自动选择系统字体）
            font_size: 字体大小
            
        Returns:
            ImageFont.ImageFont: 字体对象
        """
        # 检查缓存
        cache_key = f"{font_family}_{font_size}"
        if cache_key in self._font_cache:
            return self._font_cache[cache_key]
        
        try:
            # 获取系统字体列表
            system_fonts = self._get_system_fonts()
            
            # 尝试加载系统中文字体
            for font_path in system_fonts:
                if os.path.exists(font_path):
                    try:
                        font = ImageFont.truetype(font_path, font_size)
                        # 只在第一次加载时输出日志
                        if self._loaded_font_path != font_path:
                            self.logger.info(f"成功加载字体: {font_path}")
                            self._loaded_font_path = font_path
                        # 缓存字体
                        self._font_cache[cache_key] = font
                        return font
                    except Exception as e:
                        # 只在第一次尝试时输出警告
                        if self._loaded_font_path != font_path:
                            self.logger.warning(f"字体加载失败 {font_path}: {e}")
                        continue
            
            # 如果所有系统字体都无法加载，尝试使用用户指定的字体名称
            if font_family and font_family != "Microsoft YaHei":
                try:
                    font = ImageFont.truetype(font_family, font_size)
                    if self._loaded_font_path != font_family:
                        self.logger.info(f"使用用户指定字体: {font_family}")
                        self._loaded_font_path = font_family
                    self._font_cache[cache_key] = font
                    return font
                except Exception:
                    pass
            
            # 最后使用默认字体
            if self._loaded_font_path != "default":
                self.logger.warning("未找到合适的中文字体，使用默认字体")
                self._loaded_font_path = "default"
            font = ImageFont.load_default()
            self._font_cache[cache_key] = font
            return font
            
        except Exception as e:
            self.logger.error(f"字体加载异常: {e}")
            font = ImageFont.load_default()
            self._font_cache[cache_key] = font
            return font
    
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
            if (request.animation == "typewriter" or request.animation == "scroll") and len(image_paths) > 10:
                # 打字机效果或滚动字幕：将所有帧作为视频序列
                # 创建临时文件列表
                if self.temp_dir is None:
                    raise RuntimeError("临时目录未初始化")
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
            if (request.animation == "typewriter" or request.animation == "scroll") and len(image_paths) > 10:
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