#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单行间距验证测试
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_simple_line_spacing():
    """简单的行间距测试"""
    
    # 使用简短但清晰的文本
    story_text = """行间距测试第一行
行间距测试第二行
行间距测试第三行"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images or not audio_files:
        print("错误：未找到背景图片或音频文件")
        return False
    
    composer = VideoComposer()
    
    # 只生成一个有明显行间距的视频
    print(f"🎬 生成行间距测试视频 (行间距: 80px)...")
    
    request = VideoCompositionRequest(
        story_text=story_text,
        audio_path=str(audio_files[0]),
        background_images=[str(bg_images[0])],
        output_filename="simple_line_spacing_test.mp4",
        
        # 视频设置
        resolution="720p",
        
        # 字体设置
        font_size=60,  # 大字体
        font_color="#FFFFFF",  # 白色字体
        line_spacing=80,  # 明显的行间距
        
        # 字幕区域设置
        subtitle_area_top=15,
        subtitle_area_bottom=85,
        
        # 打字机动画设置
        animation="typewriter",
        animation_speed=2.0,
        
        # 背景设置
        background_enabled=True,
        background_color="#FF0000",  # 红色背景便于观察
        background_opacity=0.8,
        padding=10
    )
    
    try:
        result = await composer.compose_video(request)
        
        if result and result.success and os.path.exists(result.video_path):
            print(f"✅ 成功：{result.video_path}")
            print(f"📁 大小：{result.file_size / 1024 / 1024:.2f} MB")
            
            print(f"\n🔍 预期效果：")
            print(f"• 字体大小：60px")
            print(f"• 行间距：80px（文字行之间应该有明显的间隔）")
            print(f"• 背景色：红色半透明")
            print(f"• 文字色：白色")
            print(f"• 3行文字应该有清晰的间距")
            
            return True
        else:
            error_msg = result.error_message if result else "未知错误"
            print(f"❌ 失败：{error_msg}")
            return False
            
    except Exception as e:
        print(f"❌ 异常：{e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=== 简单行间距验证测试 ===")
    print("生成一个包含3行文字的视频，行间距设置为80px")
    print("如果行间距功能正常，应该看到明显的行间距效果")
    print()
    
    success = asyncio.run(test_simple_line_spacing())
    
    if success:
        print("\n🎉 测试完成！")
        print("📽️ 请观看视频：data/videos/simple_line_spacing_test.mp4")
        print("🔍 如果行间距正常，3行文字之间应该有明显的80px间距")
    else:
        print("\n❌ 测试失败！")