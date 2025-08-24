#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试打字机效果下行间距设置的脚本
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


async def test_typewriter_line_spacing():
    """测试打字机效果下的行间距"""
    
    # 准备测试数据 - 使用多行文本来测试行间距效果
    story_text = """第一行文字内容测试
第二行文字内容测试
第三行文字内容测试
第四行文字内容测试
第五行文字内容测试"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images or not audio_files:
        print("错误：未找到背景图片或音频文件")
        return False
    
    # 测试不同行间距设置
    test_configs = [
        {"name": "无行间距", "line_spacing": 0, "filename": "typewriter_spacing_0.mp4"},
        {"name": "小行间距", "line_spacing": 5, "filename": "typewriter_spacing_5.mp4"},
        {"name": "中行间距", "line_spacing": 15, "filename": "typewriter_spacing_15.mp4"},
        {"name": "大行间距", "line_spacing": 30, "filename": "typewriter_spacing_30.mp4"},
        {"name": "超大行间距", "line_spacing": 50, "filename": "typewriter_spacing_50.mp4"},
    ]
    
    composer = VideoComposer()
    results = []
    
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
            font_size=36,  # 较大字体便于观察行间距
            font_color="#FFFF00",  # 黄色字体
            line_spacing=config['line_spacing'],  # 关键测试参数
            
            # 字幕区域设置
            subtitle_area_top=20,
            subtitle_area_bottom=80,
            
            # 打字机动画设置
            animation="typewriter",
            animation_speed=1.5,
            
            # 背景设置
            background_enabled=True,
            background_color="#000080",  # 深蓝色背景便于观察
            background_opacity=0.8,
            padding=20
        )
        
        try:
            result = await composer.compose_video(request)
            
            if result and result.success and os.path.exists(result.video_path):
                print(f"   ✅ 成功：{result.video_path}")
                print(f"   📁 大小：{result.file_size / 1024 / 1024:.2f} MB")
                results.append((config['name'], True, result.video_path, config['line_spacing']))
            else:
                error_msg = result.error_message if result else "未知错误"
                print(f"   ❌ 失败：{error_msg}")
                results.append((config['name'], False, "", config['line_spacing']))
                
        except Exception as e:
            print(f"   ❌ 异常：{e}")
            results.append((config['name'], False, "", config['line_spacing']))
    
    # 输出结果摘要
    print(f"\n📊 行间距测试结果摘要：")
    print(f"{'配置':<12} {'行间距':<8} {'状态':<8} {'文件路径'}")
    print(f"{'-'*80}")
    
    for name, success, path, spacing in results:
        status = "✅ 成功" if success else "❌ 失败"
        print(f"{name:<12} {spacing:<8} {status:<8} {path}")
    
    success_count = sum(1 for _, success, _, _ in results if success)
    return success_count == len(test_configs)


if __name__ == "__main__":
    print("=== 打字机效果行间距测试 ===")
    print("生成不同行间距设置的视频，验证行间距是否生效：")
    print("• 0px - 无行间距（文字紧密排列）")
    print("• 5px - 小行间距")
    print("• 15px - 中等行间距") 
    print("• 30px - 大行间距")
    print("• 50px - 超大行间距")
    print()
    print("📝 观察要点：")
    print("• 每个视频的行间距应该明显不同")
    print("• 行间距越大，文字行之间的间隔应该越大")
    print("• 文字应该保持在设置的字幕区域内")
    print()
    
    success = asyncio.run(test_typewriter_line_spacing())
    
    if success:
        print("\n🎉 所有测试完成！")
        print("🔍 请对比查看生成的视频文件，验证行间距效果：")
        print("   • 检查不同视频中文字行之间的间距是否有明显差异")
        print("   • 确认行间距设置是否按预期生效")
    else:
        print("\n⚠️ 部分测试失败，请检查错误信息。")