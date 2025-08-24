#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对比测试不同字幕区域设置的打字机效果
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_different_subtitle_areas():
    """测试不同字幕区域设置的效果"""
    
    # 准备测试数据
    story_text = """这是一个测试文本，用于验证打字机效果在不同字幕区域内的显示效果。我们将测试文字是否能正确限制在指定的区域内显示，包括顶部10%-30%区域、中间30%-70%区域和底部70%-90%区域。"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images or not audio_files:
        print("错误：未找到背景图片或音频文件")
        return False
    
    # 测试配置
    test_configs = [
        {"name": "顶部区域", "top": 10, "bottom": 30, "filename": "typewriter_top.mp4"},
        {"name": "中间区域", "top": 30, "bottom": 70, "filename": "typewriter_middle.mp4"},
        {"name": "底部区域", "top": 70, "bottom": 90, "filename": "typewriter_bottom.mp4"},
        {"name": "标准区域", "top": 20, "bottom": 80, "filename": "typewriter_standard.mp4"},
    ]
    
    composer = VideoComposer()
    results = []
    
    for config in test_configs:
        print(f"\n🎬 生成{config['name']}视频 ({config['top']}%-{config['bottom']}%)...")
        
        request = VideoCompositionRequest(
            story_text=story_text,
            audio_path=str(audio_files[0]),
            background_images=[str(bg_images[0])],
            output_filename=config['filename'],
            
            # 视频设置
            resolution="720p",
            
            # 字体设置
            font_size=28,
            font_color="#FFFF00",  # 黄色字体便于观察
            line_spacing=6,
            
            # 字幕区域设置（关键测试点）
            subtitle_area_top=config['top'],
            subtitle_area_bottom=config['bottom'],
            
            # 打字机动画设置
            animation="typewriter",
            animation_speed=2.0,  # 较快速度
            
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
    print(f"{'配置':<10} {'状态':<8} {'文件路径'}")
    print(f"{'-'*60}")
    
    for name, success, path in results:
        status = "✅ 成功" if success else "❌ 失败"
        print(f"{name:<10} {status:<8} {path}")
    
    success_count = sum(1 for _, success, _ in results if success)
    return success_count == len(test_configs)


if __name__ == "__main__":
    print("=== 打字机效果字幕区域对比测试 ===")
    print("将生成4个视频，分别测试不同字幕区域的显示效果：")
    print("1. 顶部区域 (10%-30%)")
    print("2. 中间区域 (30%-70%)")
    print("3. 底部区域 (70%-90%)")
    print("4. 标准区域 (20%-80%)")
    print()
    
    success = asyncio.run(test_different_subtitle_areas())
    
    if success:
        print("\n🎉 所有测试完成！")
        print("💡 请查看生成的视频文件，验证打字机效果是否正确显示在各自的区域内。")
    else:
        print("\n⚠️ 部分测试失败，请检查错误信息。")