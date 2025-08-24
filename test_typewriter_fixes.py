#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试打字机效果字体缩小和滚动问题修复的脚本
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_typewriter_fixes():
    """测试打字机效果的修复"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images or not audio_files:
        print("错误：未找到背景图片或音频文件")
        return False
    
    # 测试配置
    test_configs = [
        {
            "name": "短文本测试",
            "text": "这是一个短文本测试，验证打字机效果在字幕区域内的正常显示。",
            "filename": "typewriter_short_text.mp4",
            "expected": "文字应该在字幕区域内居中显示，不会滚动"
        },
        {
            "name": "中等文本测试",
            "text": "这是一个中等长度的文本测试。我们验证当文本适中时，打字机效果能否正确显示在指定的字幕区域内。文字应该保持原始字体大小，并在区域内合理布局。",
            "filename": "typewriter_medium_text.mp4",
            "expected": "文字应该在字幕区域内显示，可能需要换行但不滚动"
        },
        {
            "name": "长文本测试",
            "text": """这是一个很长的文本测试，用于验证打字机效果在处理大量文字时的表现。在这种情况下，我们期望：第一，字体大小保持不变，不会因为文本过长而缩小；第二，当文本超出字幕区域时，应该智能地显示最新（最后）的几行文字，而不是进行连续的滚动动画；第三，一旦所有可见的文字都显示完毕，应该停止滚动，保持静态显示状态。这样可以确保用户能够清楚地看到最重要的文本内容。""",
            "filename": "typewriter_long_text.mp4",
            "expected": "字体大小保持不变，显示最后几行文字，无连续滚动"
        },
        {
            "name": "超长文本测试",
            "text": """这是一个超长文本的测试案例，专门用来验证我们修复的两个关键问题。第一个问题是字体缩小问题：在之前的版本中，当文本过长需要滚动时，新出现的文字字体会意外缩小，这影响了用户的阅读体验。现在我们应该看到所有文字都保持相同的字体大小。第二个问题是不必要的滚动问题：在之前的版本中，即使所有文字都已经完全显示，系统仍然会继续进行滚动动画，这是没有必要的。现在我们期望当所有需要显示的文字都已经出现在屏幕上时，滚动应该停止，文字应该保持静态显示状态。这两个修复将大大改善打字机效果的用户体验，使其更加符合用户的期望和实际使用需求。通过这个测试，我们可以验证修复是否成功。""",
            "filename": "typewriter_very_long_text.mp4",
            "expected": "字体保持一致，智能显示最后几行，无多余滚动"
        }
    ]
    
    composer = VideoComposer()
    results = []
    
    for config in test_configs:
        print(f"\n🎬 测试：{config['name']}")
        print(f"📝 预期效果：{config['expected']}")
        
        request = VideoCompositionRequest(
            story_text=config['text'],
            audio_path=str(audio_files[0]),
            background_images=[str(bg_images[0])],
            output_filename=config['filename'],
            
            # 视频设置
            resolution="720p",
            
            # 字体设置
            font_size=32,  # 保持固定字体大小
            font_color="#00FF00",  # 绿色字体便于观察
            line_spacing=8,
            
            # 字幕区域设置
            subtitle_area_top=25,    # 25%
            subtitle_area_bottom=75,  # 75%
            
            # 打字机动画设置
            animation="typewriter",
            animation_speed=2.0,  # 较快速度便于观察
            
            # 背景设置
            background_enabled=True,
            background_color="#000080",  # 深蓝色背景
            background_opacity=0.7,
            padding=15
        )
        
        try:
            result = await composer.compose_video(request)
            
            if result and result.success and os.path.exists(result.video_path):
                print(f"   ✅ 成功：{result.video_path}")
                print(f"   📁 大小：{result.file_size / 1024 / 1024:.2f} MB")
                results.append((config['name'], True, result.video_path))
            else:
                error_msg = result.error_message if result else "未知错误"
                print(f"   ❌ 失败：{error_msg}")
                results.append((config['name'], False, ""))
                
        except Exception as e:
            print(f"   ❌ 异常：{e}")
            results.append((config['name'], False, ""))
    
    # 输出结果摘要
    print(f"\n📊 测试结果摘要：")
    print(f"{'测试名称':<12} {'状态':<8} {'文件路径'}")
    print(f"{'-'*70}")
    
    for name, success, path in results:
        status = "✅ 成功" if success else "❌ 失败"
        print(f"{name:<12} {status:<8} {path}")
    
    success_count = sum(1 for _, success, _ in results if success)
    return success_count == len(test_configs)


if __name__ == "__main__":
    print("=== 打字机效果修复验证测试 ===")
    print("本测试验证以下修复：")
    print("1. 🔧 字体缩小问题：确保所有文字保持一致的字体大小")
    print("2. 🔧 不必要滚动问题：当所有文字显示完毕后停止滚动")
    print("3. 🎯 智能显示：长文本时只显示最后几行重要内容")
    print()
    
    success = asyncio.run(test_typewriter_fixes())
    
    if success:
        print("\n🎉 所有测试完成！")
        print("🔍 验证要点：")
        print("   • 检查字体大小是否在整个视频中保持一致")
        print("   • 确认长文本时只显示最后几行，无连续滚动")
        print("   • 验证文字是否正确限制在字幕区域内")
    else:
        print("\n⚠️ 部分测试失败，请检查错误信息。")