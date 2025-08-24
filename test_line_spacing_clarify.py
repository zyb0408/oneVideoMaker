#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
行间距概念澄清测试
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_line_spacing_concepts():
    """测试行间距概念"""
    
    # 使用清晰的测试文本
    story_text = """AAAAA
BBBBB
CCCCC
DDDDD"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images or not audio_files:
        print("错误：未找到背景图片或音频文件")
        return False
    
    composer = VideoComposer()
    
    # 测试不同的行间距概念理解
    test_configs = [
        {
            "name": "当前实现_无间距",
            "line_spacing": 0,
            "filename": "current_impl_0.mp4",
            "desc": "line_height = base_height + 0"
        },
        {
            "name": "当前实现_50px间距", 
            "line_spacing": 50,
            "filename": "current_impl_50.mp4",
            "desc": "line_height = base_height + 50"
        }
    ]
    
    for config in test_configs:
        print(f"\n🎬 生成{config['name']}...")
        print(f"📝 实现方式：{config['desc']}")
        
        request = VideoCompositionRequest(
            story_text=story_text,
            audio_path=str(audio_files[0]),
            background_images=[str(bg_images[0])],
            output_filename=config['filename'],
            
            # 视频设置
            resolution="720p",
            
            # 字体设置
            font_size=80,  # 大字体便于观察
            font_color="#00FF00",  # 绿色字体
            line_spacing=config['line_spacing'],
            
            # 字幕区域设置
            subtitle_area_top=10,
            subtitle_area_bottom=90,
            
            # 打字机动画设置
            animation="typewriter",
            animation_speed=3.0,
            
            # 背景设置
            background_enabled=True,
            background_color="#000000",  # 黑色背景
            background_opacity=0.9,
            padding=10
        )
        
        try:
            result = await composer.compose_video(request)
            
            if result and result.success and os.path.exists(result.video_path):
                print(f"   ✅ 成功：{result.video_path}")
            else:
                error_msg = result.error_message if result else "未知错误"
                print(f"   ❌ 失败：{error_msg}")
                
        except Exception as e:
            print(f"   ❌ 异常：{e}")
    
    return True


if __name__ == "__main__":
    print("=== 行间距概念澄清测试 ===")
    print()
    print("🤔 当前理解的行间距实现：")
    print("   line_height = base_line_height + line_spacing")
    print("   即：总行高 = 文字高度 + 行间距")
    print()
    print("❓ 您期望的行间距应该是：")
    print("   A. 当前实现（文字高度+间距）")
    print("   B. 纯粹的行与行之间的空隙（不包含文字高度）")
    print("   C. 其他实现方式")
    print()
    print("📽️ 生成测试视频来对比效果...")
    
    success = asyncio.run(test_line_spacing_concepts())
    
    if success:
        print("\n🎉 测试完成！")
        print("📺 请观看生成的视频：")
        print("   • current_impl_0.mp4 - 无行间距")
        print("   • current_impl_50.mp4 - 50px行间距")
        print()
        print("🤔 请告诉我：")
        print("   1. 这个效果是否符合您的期望？")
        print("   2. 如果不符合，您期望的行间距应该是什么样的？")
    else:
        print("\n❌ 测试失败！")