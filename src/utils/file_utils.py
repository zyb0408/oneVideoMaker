# -*- coding: utf-8 -*-
"""
文件工具 - 提供文件操作相关的工具函数
"""

import os
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional, Union

from .logger import LoggerMixin


class FileUtils(LoggerMixin):
    """文件工具类"""
    
    @staticmethod
    def ensure_dir(path: Union[str, Path]) -> bool:
        """
        确保目录存在
        
        Args:
            path: 目录路径
            
        Returns:
            bool: 是否成功
        """
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            FileUtils().logger.error(f"创建目录失败 {path}: {e}")
            return False
    
    @staticmethod
    def copy_file(src: str, dst: str) -> bool:
        """
        复制文件
        
        Args:
            src: 源文件路径
            dst: 目标文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            # 确保目标目录存在
            FileUtils.ensure_dir(Path(dst).parent)
            shutil.copy2(src, dst)
            return True
        except Exception as e:
            FileUtils().logger.error(f"复制文件失败 {src} -> {dst}: {e}")
            return False
    
    @staticmethod
    def move_file(src: str, dst: str) -> bool:
        """
        移动文件
        
        Args:
            src: 源文件路径
            dst: 目标文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            # 确保目标目录存在
            FileUtils.ensure_dir(Path(dst).parent)
            shutil.move(src, dst)
            return True
        except Exception as e:
            FileUtils().logger.error(f"移动文件失败 {src} -> {dst}: {e}")
            return False
    
    @staticmethod
    def delete_file(path: str) -> bool:
        """
        删除文件
        
        Args:
            path: 文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            if os.path.exists(path):
                os.remove(path)
                return True
            return False
        except Exception as e:
            FileUtils().logger.error(f"删除文件失败 {path}: {e}")
            return False
    
    @staticmethod
    def get_file_size(path: str) -> int:
        """
        获取文件大小
        
        Args:
            path: 文件路径
            
        Returns:
            int: 文件大小（字节）
        """
        try:
            return os.path.getsize(path)
        except Exception:
            return 0
    
    @staticmethod
    def get_file_extension(path: str) -> str:
        """
        获取文件扩展名
        
        Args:
            path: 文件路径
            
        Returns:
            str: 文件扩展名（不包含点号）
        """
        return Path(path).suffix.lstrip('.')
    
    @staticmethod
    def is_valid_file(path: str, extensions: Optional[List[str]] = None) -> bool:
        """
        检查文件是否有效
        
        Args:
            path: 文件路径
            extensions: 允许的扩展名列表
            
        Returns:
            bool: 是否有效
        """
        if not os.path.exists(path) or not os.path.isfile(path):
            return False
        
        if extensions:
            file_ext = FileUtils.get_file_extension(path).lower()
            return file_ext in [ext.lower() for ext in extensions]
        
        return True
    
    @staticmethod
    def create_temp_file(suffix: str = "", prefix: str = "tmp") -> str:
        """
        创建临时文件
        
        Args:
            suffix: 文件后缀
            prefix: 文件前缀
            
        Returns:
            str: 临时文件路径
        """
        fd, path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
        os.close(fd)  # 关闭文件描述符
        return path
    
    @staticmethod
    def clean_filename(filename: str) -> str:
        """
        清理文件名，移除非法字符
        
        Args:
            filename: 原始文件名
            
        Returns:
            str: 清理后的文件名
        """
        # 移除或替换非法字符
        illegal_chars = '<>:"/\\|?*'
        for char in illegal_chars:
            filename = filename.replace(char, '_')
        
        # 限制长度
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200-len(ext)] + ext
        
        return filename
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """
        格式化文件大小
        
        Args:
            size_bytes: 文件大小（字节）
            
        Returns:
            str: 格式化后的大小字符串
        """
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        size = float(size_bytes)
        
        while size >= 1024.0 and i < len(size_names) - 1:
            size /= 1024.0
            i += 1
        
        return f"{size:.1f} {size_names[i]}"