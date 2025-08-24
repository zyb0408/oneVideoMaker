#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证修正后的行间距实现
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_corrected_line_spacing():
    """测试修正后的行间距"""
    
    # 使用清晰的测试文本
    story_text = """第一行
第二行
第三行
第四行"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images or not audio_files:
        print("错误：未找到背景图片或音频文件")
        return False
    
    composer = VideoComposer()
    
    # 测试修正后的行间距
    test_configs = [
        {
            "name": "修正后_无间距",
            "line_spacing": 0,
            "filename": "corrected_spacing_0.mp4",
            "desc": "行间距0px，文字应该紧密贴合"
        },
        {
            "name": "修正后_20px间距", 
            "line_spacing": 20,
            "filename": "corrected_spacing_20.mp4",
            "desc": "行间距20px，行与行之间应该有20px空白"
        },
        {
            "name": "修正后_50px间距", 
            "line_spacing": 50,
            "filename": "corrected_spacing_50.mp4",
            "desc": "行间距50px，行与行之间应该有50px空白"
        }
    ]
    
    for config in test_configs:
        print(f"\n🎬 生成{config['name']}...")
        print(f"📝 {config['desc']}")
        
        request = VideoCompositionRequest(
            story_text=story_text,
            audio_path=str(audio_files[0]),
            background_images=[str(bg_images[0])],
            output_filename=config['filename'],
            
            # 视频设置
            resolution="720p",
            
            # 字体设置
            font_size=60,  # 大字体便于观察
            font_color="#FFFFFF",  # 白色字体
            line_spacing=config['line_spacing'],
            
            # 字幕区域设置
            subtitle_area_top=15,
            subtitle_area_bottom=85,
            
            # 打字机动画设置
            animation="typewriter",
            animation_speed=2.0,
            
            # 背景设置
            background_enabled=True,
            background_color="#000080",  # 深蓝色背景
            background_opacity=0.8,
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
            import traceback
            traceback.print_exc()
    
    return True


if __name__ == "__main__":
    print("=== 修正后的行间距测试 ===")
    print("📐 新的行间距实现：")
    print("   • 行间距 = 行与行之间的纯空白区域")
    print("   • 总高度 = 所有文字高度 + 所有行间距")
    print("   • Y坐标 = 起始位置 + 行索引 * (文字高度 + 行间距)")
    print()
    print("🎯 预期效果：")
    print("   • 0px行间距：文字行紧密贴合，无额外空白")
    print("   • 20px行间距：每两行文字之间有20px的空白区域")  
    print("   • 50px行间距：每两行文字之间有50px的空白区域")
    print()
    
    success = asyncio.run(test_corrected_line_spacing())
    
    if success:
        print("\n🎉 测试完成！")
        print("📺 请观看生成的视频验证行间距效果：")
        print("   • corrected_spacing_0.mp4 - 应该是紧密排列")
        print("   • corrected_spacing_20.mp4 - 应该有明显的行间距")
        print("   • corrected_spacing_50.mp4 - 应该有更大的行间距")
        print()
        print("🔍 这次的行间距效果是否符合您的期望？")
    else:
        print("\n❌ 测试失败！")