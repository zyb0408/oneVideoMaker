# main.py (最终修复版 v3 - 移除 method='caption')

import os
from gtts import gTTS
# 新的导入方式
from moviepy.audio.io.AudioFileClip import AudioFileClip
from moviepy.video.VideoClip import ColorClip, TextClip
from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip

# --- 1. 配置区域 (Configuration) ---
# 文件路径
TEXT_FILE = "input.txt"
AUDIO_FILE = os.path.join("output", "audio.mp3")
VIDEO_FILE = os.path.join("output", "final_video.mp4")
# 请务必确认这里的字体路径是您系统上真实存在的、并且支持中文的字体文件
FONT_FILE = "/System/Library/Fonts/STHeiti Medium.ttc" # macOS 示例路径
# FONT_FILE = "C:/Windows/Fonts/simhei.ttf" # Windows 示例路径

# 视频属性
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 25
BACKGROUND_COLOR = (0, 0, 0)      # 黑色
TEXT_COLOR = (255, 255, 255)  # 白色
FONT_SIZE = 70
TEXT_PADDING = 50

# --- 2. 函数定义 (Function Definitions) ---

def create_audio_from_text(text_file, audio_file):
    """从文本文件生成音频"""
    print("Step 1: 正在生成音频...")
    try:
        with open(text_file, 'r', encoding='utf-8') as f:
            text = f.read()
            if not text.strip():
                raise ValueError("输入文件为空或只包含空格。")
        
        tts = gTTS(text=text, lang='zh-cn')
        tts.save(audio_file)
        print(f"音频已成功保存到: {audio_file}")
        return True
    except Exception as e:
        print(f"生成音频时出错: {e}")
        return False

def create_scrolling_video(text_file, audio_file, video_file):
    """创建滚动的文字视频并合成"""
    print("Step 2: 正在创建视频...")
    try:
        audio_clip = AudioFileClip(audio_file)
        audio_duration = audio_clip.duration
        
        with open(text_file, 'r', encoding='utf-8') as f:
            text = f.read()

        background_clip = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT),
                                    color=BACKGROUND_COLOR,
                                    duration=audio_duration)

        # 创建文字剪辑（已移除 method='caption'）
        text_clip = TextClip(text,
                             font=FONT_FILE,
                             fontsize=FONT_SIZE,
                             color=TEXT_COLOR,
                             size=(VIDEO_WIDTH - 2 * TEXT_PADDING, None),
                             align='West')

        text_height = text_clip.h
        total_scroll_distance = text_height + VIDEO_HEIGHT
        scroll_speed = total_scroll_distance / audio_duration

        def scroll_position(t):
            y_pos = VIDEO_HEIGHT - (scroll_speed * t)
            x_pos = (VIDEO_WIDTH - text_clip.w) / 2
            return (x_pos, y_pos)

        scrolling_text = text_clip.set_position(scroll_position).set_duration(audio_duration)

        final_video = CompositeVideoClip([background_clip, scrolling_text])
        final_video = final_video.set_audio(audio_clip)

        final_video.write_videofile(video_file, fps=VIDEO_FPS, codec='libx264')
        print(f"视频已成功创建: {video_file}")

    except Exception as e:
        print(f"创建视频时出错: {e}")


# --- 3. 主程序入口 (Main Execution) ---

if __name__ == '__main__':
    # 确保输出文件夹存在
    if not os.path.exists("output"):
        os.makedirs("output")
        
    if create_audio_from_text(TEXT_FILE, AUDIO_FILE):
        create_scrolling_video(TEXT_FILE, AUDIO_FILE, VIDEO_FILE)