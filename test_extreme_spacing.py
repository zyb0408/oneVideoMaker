#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
极端行间距对比测试
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_extreme_line_spacing():
    """测试极端行间距对比"""
    
    # 使用简短的多行文本便于观察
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
    
    # 极端对比测试
    test_configs = [
        {"name": "紧密排列", "line_spacing": 0, "filename": "extreme_spacing_0.mp4"},
        {"name": "超大间距", "line_spacing": 100, "filename": "extreme_spacing_100.mp4"},
    ]
    
    composer = VideoComposer()
    
    for config in test_configs:
        print(f"\n🎬 生成{config['name']}视频 (行间距: {config['line_spacing']}px)...")
        
        request = VideoCompositionRequest(
            story_text=story_text,
            audio_path=str(audio_files[0]),
            background_images=[str(bg_images[0])],
            output_filename=config['filename'],
            
            # 视频设置
            resolution="720p",
            
            # 字体设置
            font_size=48,  # 超大字体便于观察
            font_color="#FFFF00",  # 黄色字体
            line_spacing=config['line_spacing'],  # 极端测试参数
            
            # 字幕区域设置
            subtitle_area_top=10,
            subtitle_area_bottom=90,
            
            # 打字机动画设置
            animation="typewriter",
            animation_speed=3.0,  # 快速便于观察
            
            # 背景设置
            background_enabled=True,
            background_color="#000080",  # 深蓝色背景
            background_opacity=0.9,
            padding=10
        )
        
        try:
            result = await composer.compose_video(request)
            
            if result and result.success and os.path.exists(result.video_path):
                print(f"   ✅ 成功：{result.video_path}")
                print(f"   📁 大小：{result.file_size / 1024 / 1024:.2f} MB")
                
                # 添加调试信息
                print(f"   🔍 调试信息：")
                print(f"      - 行间距设置：{config['line_spacing']}px")
                print(f"      - 字体大小：48px")
                print(f"      - 文本内容：4行")
            else:
                error_msg = result.error_message if result else "未知错误"
                print(f"   ❌ 失败：{error_msg}")
                
        except Exception as e:
            print(f"   ❌ 异常：{e}")
            import traceback
            traceback.print_exc()
    
    return True


if __name__ == "__main__":
    print("=== 极端行间距对比测试 ===")
    print("这个测试生成两个视频：")
    print("1. 行间距 0px - 文字行应该紧密贴合")
    print("2. 行间距 100px - 文字行之间应该有巨大间隔")
    print()
    print("🔍 如果行间距功能正常，两个视频应该有极明显的差异！")
    print()
    
    success = asyncio.run(test_extreme_line_spacing())
    
    if success:
        print("\n🎉 极端测试完成！")
        print("📽️ 请对比观看以下视频：")
        print("   • data/videos/extreme_spacing_0.mp4 （紧密排列）")
        print("   • data/videos/extreme_spacing_100.mp4 （超大间距）")
        print("🔍 如果两个视频的行间距没有明显差异，说明存在问题！")
    else:
        print("\n❌ 测试失败！")