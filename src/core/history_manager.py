# -*- coding: utf-8 -*-
"""
历史记录管理器 - 保存和管理生成历史
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict

from ..utils.logger import LoggerMixin
from .config_manager import config_manager


@dataclass
class HistoryRecord:
    """历史记录项"""
    id: str
    type: str  # story, audio, video
    title: str
    description: str
    file_path: str
    created_at: datetime
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HistoryRecord':
        """从字典创建"""
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        return cls(**data)


class HistoryManager(LoggerMixin):
    """历史记录管理器"""
    
    def __init__(self, history_file: str = "src/data/history.json"):
        """
        初始化历史记录管理器
        
        Args:
            history_file: 历史记录文件路径
        """
        self.history_file = Path(history_file)
        self.records: List[HistoryRecord] = []
        
        # 确保目录存在
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 加载历史记录
        self.load_history()
    
    def load_history(self) -> bool:
        """
        加载历史记录
        
        Returns:
            bool: 是否成功加载
        """
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.records = []
                for record_data in data.get('records', []):
                    try:
                        record = HistoryRecord.from_dict(record_data)
                        self.records.append(record)
                    except Exception as e:
                        self.logger.warning(f"跳过无效的历史记录: {e}")
                
                self.logger.info(f"加载了 {len(self.records)} 条历史记录")
                return True
            else:
                self.logger.info("历史记录文件不存在，将创建新文件")
                return True
                
        except Exception as e:
            self.logger.error(f"加载历史记录失败: {e}")
            self.records = []
            return False
    
    def save_history(self) -> bool:
        """
        保存历史记录
        
        Returns:
            bool: 是否成功保存
        """
        try:
            # 限制记录数量
            max_records = config_manager.get("history.max_records", 100)
            if len(self.records) > max_records:
                # 保留最新的记录
                self.records = sorted(self.records, key=lambda x: x.created_at, reverse=True)[:max_records]
            
            data = {
                'version': '1.0',
                'created_at': datetime.now().isoformat(),
                'total_records': len(self.records),
                'records': [record.to_dict() for record in self.records]
            }
            
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"保存了 {len(self.records)} 条历史记录")
            return True
            
        except Exception as e:
            self.logger.error(f"保存历史记录失败: {e}")
            return False
    
    def add_record(self, record: HistoryRecord) -> bool:
        """
        添加历史记录
        
        Args:
            record: 历史记录项
            
        Returns:
            bool: 是否成功添加
        """
        try:
            # 检查文件是否存在
            if record.file_path and not os.path.exists(record.file_path):
                self.logger.warning(f"文件不存在，仍将添加记录: {record.file_path}")
            
            self.records.append(record)
            
            # 自动保存
            auto_save = config_manager.get("history.auto_save", True)
            if auto_save:
                self.save_history()
            
            self.logger.info(f"添加历史记录: {record.title}")
            return True
            
        except Exception as e:
            self.logger.error(f"添加历史记录失败: {e}")
            return False
    
    def remove_record(self, record_id: str) -> bool:
        """
        删除历史记录
        
        Args:
            record_id: 记录ID
            
        Returns:
            bool: 是否成功删除
        """
        try:
            original_count = len(self.records)
            self.records = [r for r in self.records if r.id != record_id]
            
            if len(self.records) < original_count:
                self.save_history()
                self.logger.info(f"删除历史记录: {record_id}")
                return True
            else:
                self.logger.warning(f"未找到要删除的记录: {record_id}")
                return False
                
        except Exception as e:
            self.logger.error(f"删除历史记录失败: {e}")
            return False
    
    def get_records(
        self, 
        record_type: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> List[HistoryRecord]:
        """
        获取历史记录
        
        Args:
            record_type: 记录类型过滤
            limit: 限制数量
            offset: 偏移量
            
        Returns:
            list: 历史记录列表
        """
        try:
            records = self.records
            
            # 类型过滤
            if record_type:
                records = [r for r in records if r.type == record_type]
            
            # 按时间倒序排列
            records = sorted(records, key=lambda x: x.created_at, reverse=True)
            
            # 分页
            if offset > 0:
                records = records[offset:]
            
            if limit:
                records = records[:limit]
            
            return records
            
        except Exception as e:
            self.logger.error(f"获取历史记录失败: {e}")
            return []
    
    def get_record_by_id(self, record_id: str) -> Optional[HistoryRecord]:
        """
        根据ID获取记录
        
        Args:
            record_id: 记录ID
            
        Returns:
            HistoryRecord: 记录对象，如果不存在则返回None
        """
        for record in self.records:
            if record.id == record_id:
                return record
        return None
    
    def search_records(self, keyword: str) -> List[HistoryRecord]:
        """
        搜索历史记录
        
        Args:
            keyword: 搜索关键词
            
        Returns:
            list: 匹配的历史记录列表
        """
        try:
            keyword = keyword.lower()
            results = []
            
            for record in self.records:
                if (keyword in record.title.lower() or 
                    keyword in record.description.lower() or
                    keyword in record.file_path.lower()):
                    results.append(record)
            
            # 按时间倒序排列
            results = sorted(results, key=lambda x: x.created_at, reverse=True)
            
            return results
            
        except Exception as e:
            self.logger.error(f"搜索历史记录失败: {e}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取历史记录统计信息
        
        Returns:
            dict: 统计信息
        """
        try:
            total = len(self.records)
            
            # 按类型统计
            by_type = {}
            for record in self.records:
                by_type[record.type] = by_type.get(record.type, 0) + 1
            
            # 按日期统计
            by_date = {}
            for record in self.records:
                date_str = record.created_at.strftime('%Y-%m-%d')
                by_date[date_str] = by_date.get(date_str, 0) + 1
            
            # 最近记录
            recent_records = sorted(self.records, key=lambda x: x.created_at, reverse=True)[:5]
            
            return {
                'total': total,
                'by_type': by_type,
                'by_date': by_date,
                'recent': [r.to_dict() for r in recent_records]
            }
            
        except Exception as e:
            self.logger.error(f"获取统计信息失败: {e}")
            return {}
    
    def cleanup_invalid_records(self) -> int:
        """
        清理无效的历史记录（文件不存在的记录）
        
        Returns:
            int: 清理的记录数量
        """
        try:
            original_count = len(self.records)
            valid_records = []
            
            for record in self.records:
                if not record.file_path or os.path.exists(record.file_path):
                    valid_records.append(record)
                else:
                    self.logger.info(f"清理无效记录: {record.title} - {record.file_path}")
            
            self.records = valid_records
            cleaned_count = original_count - len(self.records)
            
            if cleaned_count > 0:
                self.save_history()
                self.logger.info(f"清理了 {cleaned_count} 条无效记录")
            
            return cleaned_count
            
        except Exception as e:
            self.logger.error(f"清理无效记录失败: {e}")
            return 0
    
    def export_history(self, export_path: str) -> bool:
        """
        导出历史记录
        
        Args:
            export_path: 导出文件路径
            
        Returns:
            bool: 是否成功导出
        """
        try:
            export_data = {
                'exported_at': datetime.now().isoformat(),
                'total_records': len(self.records),
                'records': [record.to_dict() for record in self.records]
            }
            
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"历史记录导出成功: {export_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出历史记录失败: {e}")
            return False
    
    def clear_history(self, record_type: Optional[str] = None) -> int:
        """
        清空历史记录
        
        Args:
            record_type: 要清空的记录类型，None表示清空所有
            
        Returns:
            int: 清空的记录数量
        """
        try:
            original_count = len(self.records)
            
            if record_type:
                self.records = [r for r in self.records if r.type != record_type]
            else:
                self.records = []
            
            cleared_count = original_count - len(self.records)
            
            if cleared_count > 0:
                self.save_history()
                self.logger.info(f"清空了 {cleared_count} 条历史记录")
            
            return cleared_count
            
        except Exception as e:
            self.logger.error(f"清空历史记录失败: {e}")
            return 0
    
    def create_story_record(
        self, 
        title: str, 
        file_path: str, 
        template_type: str,
        provider: str,
        word_count: int
    ) -> HistoryRecord:
        """
        创建故事记录
        
        Args:
            title: 标题
            file_path: 文件路径
            template_type: 模板类型
            provider: 提供商
            word_count: 字数
            
        Returns:
            HistoryRecord: 历史记录
        """
        return HistoryRecord(
            id=f"story_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(file_path) % 10000:04d}",
            type="story",
            title=title,
            description=f"{template_type}故事，{word_count}字",
            file_path=file_path,
            created_at=datetime.now(),
            metadata={
                'template_type': template_type,
                'provider': provider,
                'word_count': word_count
            }
        )
    
    def create_audio_record(
        self, 
        title: str, 
        file_path: str,
        provider: str,
        duration: float,
        voice: str
    ) -> HistoryRecord:
        """
        创建音频记录
        
        Args:
            title: 标题
            file_path: 文件路径
            provider: TTS提供商
            duration: 时长
            voice: 声音
            
        Returns:
            HistoryRecord: 历史记录
        """
        return HistoryRecord(
            id=f"audio_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(file_path) % 10000:04d}",
            type="audio",
            title=title,
            description=f"{provider}生成，时长{duration:.1f}秒",
            file_path=file_path,
            created_at=datetime.now(),
            metadata={
                'provider': provider,
                'duration': duration,
                'voice': voice
            }
        )
    
    def create_video_record(
        self, 
        title: str, 
        file_path: str,
        resolution: str,
        duration: float,
        file_size: int
    ) -> HistoryRecord:
        """
        创建视频记录
        
        Args:
            title: 标题
            file_path: 文件路径
            resolution: 分辨率
            duration: 时长
            file_size: 文件大小
            
        Returns:
            HistoryRecord: 历史记录
        """
        return HistoryRecord(
            id=f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(file_path) % 10000:04d}",
            type="video",
            title=title,
            description=f"{resolution}视频，时长{duration:.1f}秒",
            file_path=file_path,
            created_at=datetime.now(),
            metadata={
                'resolution': resolution,
                'duration': duration,
                'file_size': file_size
            }
        )


# 全局历史记录管理器实例
history_manager = HistoryManager()