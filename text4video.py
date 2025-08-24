# main.py (最终修复版 v5 - 使用 textwrap 预处理文本)

import os
import textwrap
from gtts import gTTS
from moviepy.audio.io.AudioFileClip import AudioFileClip
from moviepy.video.VideoClip import ColorClip, TextClip
from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip

# --- 1. 配置区域 (Configuration) ---
TEXT_FILE = "input.txt"
AUDIO_FILE = os.path.join("output", "audio.mp3")
VIDEO_FILE = os.path.join("output", "final_video.mp4")

# 请务必确认这里的字体路径是您系统上真实存在的、并且支持中文的字体文件
# FONT_FILE = "/System/Library/Fonts/STHeiti Medium.ttc" # macOS 示例路径
FONT_FILE = "C:/Windows/Fonts/simhei.ttf" # Windows 示例路径

# 视频属性
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 25
BACKGROUND_COLOR = (0, 0, 0)
TEXT_COLOR = (255, 255, 255)
FONT_SIZE = 70

# 新增：文本自动换行的宽度（以字符数为单位）
# 您可以根据字体大小和视频宽度调整此数值
# 对于较大的字体，这个值应该较小
WRAP_WIDTH = 20 

# --- 2. 函数定义 (Function Definitions) ---

def create_audio_from_text(text_file, audio_file):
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
    print("Step 2: 正在创建视频...")
    try:
        audio_clip = AudioFileClip(audio_file)
        audio_duration = audio_clip.duration
        
        with open(text_file, 'r', encoding='utf-8') as f:
            original_text = f.read()

        # --- 核心改动：使用 textwrap 进行文本预处理 ---
        wrapper = textwrap.TextWrapper(width=WRAP_WIDTH)
        wrapped_text = "\n".join(wrapper.wrap(original_text))
        print("--- 文本自动换行预览 ---\n" + wrapped_text)
        print("------------------------")

        background_clip = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT),
                                    color=BACKGROUND_COLOR,
                                    duration=audio_duration)

        # 创建文字剪辑（不再使用 size 参数，传入已换行好的文本）
        text_clip = TextClip(wrapped_text,
                             font=FONT_FILE,
                             fontsize=FONT_SIZE,
                             color=TEXT_COLOR,
                             align='West') # align 在没有 size 的情况下是安全的

        text_height = text_clip.h
        total_scroll_distance = text_height + VIDEO_HEIGHT
        scroll_speed = total_scroll_distance / audio_duration

        def scroll_position(t):
            y_pos = VIDEO_HEIGHT - (scroll_speed * t)
            # 水平居中文字块
            x_pos = 'center'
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
    if not os.path.exists("output"):
        os.makedirs("output")
        
    if create_audio_from_text(TEXT_FILE, AUDIO_FILE):
        create_scrolling_video(TEXT_FILE, AUDIO_FILE, VIDEO_FILE)