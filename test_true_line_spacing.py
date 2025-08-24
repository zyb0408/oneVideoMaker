#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证真正的行间距实现
行间距 = 行与行之间的纯空白区域
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_true_line_spacing():
    """测试真正的行间距（行与行之间的空隙）"""
    
    # 使用清晰的测试文本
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
    
    # 测试真正的行间距实现
    test_configs = [
        {
            "name": "真正行间距_0px",
            "line_spacing": 0,
            "filename": "true_line_spacing_0.mp4",
            "desc": "0px行间距，文字行应该紧密贴合，无额外空白"
        },
        {
            "name": "真正行间距_30px", 
            "line_spacing": 30,
            "filename": "true_line_spacing_30.mp4",
            "desc": "30px行间距，每两行文字之间应该有30px纯空白"
        },
        {
            "name": "真正行间距_60px", 
            "line_spacing": 60,
            "filename": "true_line_spacing_60.mp4",
            "desc": "60px行间距，每两行文字之间应该有60px纯空白"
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
            font_size=64,  # 大字体便于观察行间距
            font_color="#FFFF00",  # 黄色字体，便于观察
            line_spacing=config['line_spacing'],
            
            # 字幕区域设置
            subtitle_area_top=20,
            subtitle_area_bottom=80,
            
            # 打字机动画设置
            animation="typewriter",
            animation_speed=2.0,  # 较快便于观察
            
            # 背景设置
            background_enabled=True,
            background_color="#000080",  # 深蓝色背景，形成对比
            background_opacity=0.8,
            padding=15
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
    print("=== 真正的行间距实现验证 ===")
    print()
    print("🎯 修正后的行间距定义：")
    print("   • 行间距 = 行与行之间的纯空白区域")
    print("   • 不包含文字本身的高度")
    print("   • Y坐标 = 起始位置 + 行索引 * 文字高度 + 累积行间距")
    print()
    print("📏 计算公式：")
    print("   • 总高度 = (行数 * 文字高度) + ((行数-1) * 行间距)")
    print("   • 第N行Y坐标 = 起始Y + N * 文字高度 + N * 行间距")
    print()
    print("🔍 预期效果对比：")
    print("   • 0px：行与行紧贴，没有任何空隙")
    print("   • 30px：每两行之间有明显的30像素空白")
    print("   • 60px：每两行之间有更大的60像素空白")
    print()
    
    success = asyncio.run(test_true_line_spacing())
    
    if success:
        print("\n🎉 测试完成！")
        print("📺 请观看生成的视频验证真正的行间距效果：")
        print("   • true_line_spacing_0.mp4 - 紧密排列")
        print("   • true_line_spacing_30.mp4 - 30px行间距")
        print("   • true_line_spacing_60.mp4 - 60px行间距")
        print()
        print("✅ 这次应该是真正的'行间距'而不是'行后距离'了！")
        print("🤔 请观看视频，确认是否符合您对'行间距'的理解？")
    else:
        print("\n❌ 测试失败！")