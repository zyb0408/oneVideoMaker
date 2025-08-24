#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试打字机效果在指定区域内显示的脚本
"""

import asyncio
import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.video_composer import VideoComposer, VideoCompositionRequest


def test_typewriter_in_subtitle_area():
    """测试打字机效果在字幕区域内显示"""
    
    # 准备测试数据 - 使用长文本来测试滚动效果
    story_text = """这是一个关于勇敢冒险的故事。在遥远的古代，有一位年轻的骑士，他的名字叫做亚瑟。亚瑟从小就梦想着成为一名伟大的英雄，保护无辜的人民免受邪恶势力的侵害。

有一天，邪恶的巫师占领了王国的城堡，并且绑架了美丽的公主。整个王国陷入了黑暗和恐惧之中，人民生活在水深火热当中。国王发布了悬赏令，谁能够救出公主并且击败邪恶巫师，就能够获得公主的手以及王国一半的财富。

许多勇敢的骑士都尝试过营救公主，但是都失败了。邪恶巫师的魔法实在太强大了，他的城堡被重重魔法保护着，任何人都无法接近。但是亚瑟并没有放弃，他相信正义一定能够战胜邪恶。

亚瑟开始了漫长的准备过程。他寻找传说中的神剑，这把剑据说能够破除一切邪恶的魔法。经过千辛万苦的寻找，他终于在一座古老的神庙中找到了这把神剑。

拿到神剑后，亚瑟骑着他忠诚的战马，向着邪恶巫师的城堡进发。一路上他遇到了各种各样的困难和挑战，有凶猛的怪物，有危险的陷阱，还有迷惑人心的幻象。但是亚瑟凭借着坚定的意志和神剑的力量，一一克服了这些障碍。

最终，亚瑟到达了邪恶巫师的城堡。在激烈的战斗中，他用神剑击败了邪恶巫师，救出了公主，拯救了整个王国。从此以后，亚瑟和公主过上了幸福快乐的生活，王国也恢复了和平与繁荣。这个故事告诉我们，只要有勇气和坚持，正义终将战胜邪恶。希望您喜欢最终的效果。"""
    
    # 查找可用的背景图片和音频
    data_dir = project_root / "data"
    bg_images = list(data_dir.glob("images/*.jpg")) + list(data_dir.glob("images/*.png")) + list(data_dir.glob("images/*.JPG")) + list(data_dir.glob("images/*.PNG"))
    audio_files = list(data_dir.glob("audio/*.mp3")) + list(data_dir.glob("audio/*.wav"))
    
    if not bg_images:
        print("错误：未找到背景图片文件")
        return False
        
    if not audio_files:
        print("错误：未找到音频文件")
        return False
    
    # 创建输出目录
    output_dir = project_root / "output"
    output_dir.mkdir(exist_ok=True)
    
    # 创建合成请求
    request = VideoCompositionRequest(
        story_text=story_text,
        audio_path=str(audio_files[0]),
        background_images=[str(bg_images[0])],
        output_filename="test_typewriter_area.mp4",
        
        # 视频设置
        resolution="720p",
        
        # 字体设置
        font_size=32,
        font_color="#FFFFFF",
        line_spacing=8,
        
        # 字幕区域设置（重点测试）
        subtitle_area_top=20,    # 20%
        subtitle_area_bottom=80,  # 80%
        
        # 打字机动画设置
        animation="typewriter",  # 重点：测试打字机效果
        animation_speed=1.5,     # 稍微快一点，便于观察
        
        # 背景设置
        background_enabled=True,
        background_color="#000000",
        background_opacity=0.7,
        padding=15
    )
    
    print(f"测试配置：")
    print(f"- 故事文本长度：{len(story_text)} 字符")
    print(f"- 背景图片：{bg_images[0].name}")
    print(f"- 音频文件：{audio_files[0].name}")
    print(f"- 字幕区域：{request.subtitle_area_top}% - {request.subtitle_area_bottom}%")
    print(f"- 动画类型：{request.animation}")
    print(f"- 动画速度：{request.animation_speed}x")
    print(f"- 输出文件：{request.output_filename}")
    print()
    
    # 开始合成
    try:
        composer = VideoComposer()
        
        async def run_composition():
            result = await composer.compose_video(request)
            return result
        
        print("开始生成打字机效果视频...")
        result = asyncio.run(run_composition())
        
        if result and result.success and os.path.exists(result.video_path):
            print(f"✅ 视频生成成功：{result.video_path}")
            print(f"📁 文件大小：{result.file_size / 1024 / 1024:.2f} MB")
            print(f"⏱️ 视频时长：{result.duration:.2f} 秒")
            return True
        else:
            error_msg = result.error_message if result else "未知错误"
            print(f"❌ 视频生成失败：{error_msg}")
            return False
            
    except Exception as e:
        print(f"❌ 视频生成失败：{e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=== 打字机效果区域限制测试 ===")
    print("测试内容：")
    print("1. 打字机效果是否正确显示在20%-80%区域内")
    print("2. 长文本是否在字幕区域内滚动显示")
    print("3. 字符逐个显示效果是否正常")
    print("4. 文字是否在指定区域内居中显示")
    print()
    
    success = test_typewriter_in_subtitle_area()
    
    if success:
        print("\n🎉 测试完成！请查看生成的视频文件验证修复效果。")
        print("📌 预期效果：")
        print("   - 打字机效果的文字只在视频高度20%-80%区域内显示")
        print("   - 文本过长时会在该区域内滚动")
        print("   - 字符逐个显示，最后完整显示所有文字")
    else:
        print("\n❌ 测试失败！请检查错误信息。")