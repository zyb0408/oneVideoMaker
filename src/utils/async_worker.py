# -*- coding: utf-8 -*-
"""
异步工作线程 - 用于在GUI中执行耗时任务而不阻塞界面
"""

import asyncio
from typing import Any, Callable, Optional
from PySide6.QtCore import QThread, QObject, Signal, QMutex
from ..utils.logger import LoggerMixin


class AsyncWorker(QObject, LoggerMixin):
    """异步工作器基类"""
    
    # 信号定义
    started = Signal()
    finished = Signal(object)  # 完成信号，传递结果
    error = Signal(str)        # 错误信号，传递错误信息
    progress = Signal(int)     # 进度信号，传递进度百分比
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_cancelled = False
        self._mutex = QMutex()
    
    def cancel(self):
        """取消任务"""
        self._mutex.lock()
        try:
            self._is_cancelled = True
        finally:
            self._mutex.unlock()
    
    def is_cancelled(self) -> bool:
        """检查是否已被取消"""
        self._mutex.lock()
        try:
            return self._is_cancelled
        finally:
            self._mutex.unlock()
    
    def run(self):
        """运行任务（子类需要重写此方法）"""
        raise NotImplementedError


class StoryGenerationWorker(AsyncWorker):
    """故事生成工作器"""
    
    # 流式输出信号
    content_received = Signal(str)
    
    def __init__(self, story_generator, request, parent=None):
        super().__init__(parent)
        self.story_generator = story_generator
        self.request = request
    
    async def run_async(self):
        """异步运行故事生成"""
        try:
            self.started.emit()
            
            # 使用异步上下文管理器
            async with self.story_generator:
                # 检查是否被取消
                if self.is_cancelled():
                    return
                
                content_parts = []
                
                # 流式生成故事
                async for content in self.story_generator.generate_story_stream(
                    self.request,
                    progress_callback=lambda text: self.content_received.emit(text)
                ):
                    if self.is_cancelled():
                        return
                    
                    content_parts.append(content)
                
                # 完整的故事内容
                full_content = ''.join(content_parts)
                
                # 创建结果对象
                from ..core.story_generator import StoryGenerationResult
                from ..core.config_manager import config_manager
                from datetime import datetime
                
                provider_config = config_manager.get_current_llm_provider()
                provider_name = config_manager.get("selected_llm_provider", "unknown")
                model_name = provider_config.get("model", "unknown") if provider_config else "unknown"
                
                result = StoryGenerationResult(
                    content=full_content,
                    request=self.request,
                    generated_at=datetime.now(),
                    provider=provider_name,
                    model=model_name,
                    success=True
                )
                
                self.finished.emit(result)
                
        except Exception as e:
            self.logger.error(f"故事生成工作器执行失败: {e}")
            self.error.emit(str(e))


class TTSGenerationWorker(AsyncWorker):
    """TTS生成工作器"""
    
    def __init__(self, tts_generator, text, provider=None, voice_params=None, output_filename=None, parent=None):
        super().__init__(parent)
        self.tts_generator = tts_generator
        self.text = text
        self.provider = provider
        self.voice_params = voice_params or {}
        self.output_filename = output_filename
    
    async def run_async(self):
        """异步运行TTS生成"""
        try:
            self.started.emit()
            self.progress.emit(10)
            
            if self.is_cancelled():
                return
            
            # 生成音频
            result = await self.tts_generator.generate_audio(
                text=self.text,
                provider=self.provider,
                voice_params=self.voice_params,
                output_filename=self.output_filename
            )
            
            if self.is_cancelled():
                return
            
            self.progress.emit(100)
            self.finished.emit(result)
            
        except Exception as e:
            self.logger.error(f"TTS生成工作器执行失败: {e}")
            self.error.emit(str(e))


class VideoCompositionWorker(AsyncWorker):
    """视频合成工作器"""
    
    def __init__(self, video_composer, request, parent=None):
        super().__init__(parent)
        self.video_composer = video_composer
        self.request = request
    
    async def run_async(self):
        """异步运行视频合成"""
        try:
            self.started.emit()
            
            if self.is_cancelled():
                return
            
            # 带进度回调的视频合成
            result = await self.video_composer.compose_video(
                self.request,
                progress_callback=lambda progress: self.progress.emit(progress)
            )
            
            if self.is_cancelled():
                return
            
            self.finished.emit(result)
            
        except Exception as e:
            self.logger.error(f"视频合成工作器执行失败: {e}")
            self.error.emit(str(e))


class AsyncWorkerThread(QThread):
    """异步工作线程"""
    
    def __init__(self, worker: AsyncWorker, parent=None):
        super().__init__(parent)
        self.worker = worker
        self.loop = None
    
    def run(self):
        """运行线程"""
        try:
            # 创建新的事件循环
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            
            # 运行异步任务
            self.loop.run_until_complete(self.worker.run_async())
            
        except Exception as e:
            self.worker.error.emit(str(e))
        finally:
            if self.loop:
                self.loop.close()
    
    def stop(self):
        """停止线程"""
        if self.worker:
            self.worker.cancel()
        
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.loop.stop)


class TaskManager(QObject, LoggerMixin):
    """任务管理器"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.active_threads = []
    
    def run_story_generation(
        self, 
        story_generator, 
        request,
        content_callback: Optional[Callable[[str], None]] = None,
        finished_callback: Optional[Callable[[Any], None]] = None,
        error_callback: Optional[Callable[[str], None]] = None
    ) -> AsyncWorkerThread:
        """
        运行故事生成任务
        
        Args:
            story_generator: 故事生成器
            request: 生成请求
            content_callback: 内容接收回调
            finished_callback: 完成回调
            error_callback: 错误回调
            
        Returns:
            AsyncWorkerThread: 工作线程
        """
        worker = StoryGenerationWorker(story_generator, request)
        thread = AsyncWorkerThread(worker)
        
        # 连接信号
        if content_callback:
            worker.content_received.connect(content_callback)
        if finished_callback:
            worker.finished.connect(finished_callback)
        if error_callback:
            worker.error.connect(error_callback)
        
        # 启动线程
        thread.start()
        self.active_threads.append(thread)
        
        # 线程完成时清理
        thread.finished.connect(lambda: self._cleanup_thread(thread))
        
        return thread
    
    def run_tts_generation(
        self,
        tts_generator,
        text: str,
        provider: Optional[str] = None,
        voice_params: Optional[dict] = None,
        output_filename: Optional[str] = None,
        progress_callback: Optional[Callable[[int], None]] = None,
        finished_callback: Optional[Callable[[Any], None]] = None,
        error_callback: Optional[Callable[[str], None]] = None
    ) -> AsyncWorkerThread:
        """
        运行TTS生成任务
        
        Args:
            tts_generator: TTS生成器
            text: 文本内容
            provider: TTS提供商
            voice_params: 语音参数
            output_filename: 输出文件名
            progress_callback: 进度回调
            finished_callback: 完成回调
            error_callback: 错误回调
            
        Returns:
            AsyncWorkerThread: 工作线程
        """
        worker = TTSGenerationWorker(
            tts_generator, text, provider, voice_params, output_filename
        )
        thread = AsyncWorkerThread(worker)
        
        # 连接信号
        if progress_callback:
            worker.progress.connect(progress_callback)
        if finished_callback:
            worker.finished.connect(finished_callback)
        if error_callback:
            worker.error.connect(error_callback)
        
        # 启动线程
        thread.start()
        self.active_threads.append(thread)
        
        # 线程完成时清理
        thread.finished.connect(lambda: self._cleanup_thread(thread))
        
        return thread
    
    def run_video_composition(
        self,
        video_composer,
        request,
        progress_callback: Optional[Callable[[int], None]] = None,
        finished_callback: Optional[Callable[[Any], None]] = None,
        error_callback: Optional[Callable[[str], None]] = None
    ) -> AsyncWorkerThread:
        """
        运行视频合成任务
        
        Args:
            video_composer: 视频合成器
            request: 合成请求
            progress_callback: 进度回调
            finished_callback: 完成回调
            error_callback: 错误回调
            
        Returns:
            AsyncWorkerThread: 工作线程
        """
        worker = VideoCompositionWorker(video_composer, request)
        thread = AsyncWorkerThread(worker)
        
        # 连接信号
        if progress_callback:
            worker.progress.connect(progress_callback)
        if finished_callback:
            worker.finished.connect(finished_callback)
        if error_callback:
            worker.error.connect(error_callback)
        
        # 启动线程
        thread.start()
        self.active_threads.append(thread)
        
        # 线程完成时清理
        thread.finished.connect(lambda: self._cleanup_thread(thread))
        
        return thread
    
    def _cleanup_thread(self, thread: AsyncWorkerThread):
        """清理已完成的线程"""
        if thread in self.active_threads:
            self.active_threads.remove(thread)
        
        thread.deleteLater()
    
    def cancel_all_tasks(self):
        """取消所有活动任务"""
        for thread in self.active_threads[:]:  # 创建副本以避免修改过程中的问题
            thread.stop()
            thread.wait(3000)  # 等待3秒
            
        self.active_threads.clear()
        self.logger.info("所有任务已取消")
    
    def get_active_task_count(self) -> int:
        """获取活动任务数量"""
        return len(self.active_threads)