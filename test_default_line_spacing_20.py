#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证行间距默认值修改为20px
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_default_line_spacing():
    """测试新的默认行间距值"""
    
    # 使用简单的测试文本
    story_text = """第一行文字
第二行文字  
第三行文字
第四行文字"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images or not audio_files:
        print("错误：未找到背景图片或音频文件")
        return False
    
    composer = VideoComposer()
    
    print(f"🎬 测试默认行间距值...")
    
    # 创建请求时不指定line_spacing，使用默认值
    request = VideoCompositionRequest(
        story_text=story_text,
        audio_path=str(audio_files[0]),
        background_images=[str(bg_images[0])],
        output_filename="test_default_line_spacing_20.mp4",
        
        # 视频设置
        resolution="720p",
        
        # 字体设置 - 注意这里不指定line_spacing，使用默认值
        font_size=60,
        font_color="#FFFFFF",
        
        # 字幕区域设置
        subtitle_area_top=20,
        subtitle_area_bottom=80,
        
        # 打字机动画设置
        animation="typewriter",
        animation_speed=2.0,
        
        # 背景设置
        background_enabled=True,
        background_color="#000080",
        background_opacity=0.8,
        padding=15
    )
    
    print(f"📝 请求中的行间距值: {request.line_spacing}px")
    
    try:
        result = await composer.compose_video(request)
        
        if result and result.success and os.path.exists(result.video_path):
            print(f"   ✅ 成功：{result.video_path}")
            return True
        else:
            error_msg = result.error_message if result else "未知错误"
            print(f"   ❌ 失败：{error_msg}")
            return False
            
    except Exception as e:
        print(f"   ❌ 异常：{e}")
        return False


if __name__ == "__main__":
    print("=== 行间距默认值测试 ===")
    print("🎯 验证修改后的行间距默认值")
    print("📏 期望的默认值：20px")
    print()
    
    success = asyncio.run(test_default_line_spacing())
    
    if success:
        print("\n🎉 测试完成！")
        print("📺 请观看生成的视频：test_default_line_spacing_20.mp4")
        print("🔍 验证行间距是否为20px的效果")
    else:
        print("\n❌ 测试失败！")