# main.py

import os
from gtts import gTTS
from moviepy.audio.io.AudioFileClip import AudioFileClip
from moviepy.video.VideoClip import ColorClip, TextClip
from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip

# --- 1. 配置区域 (Configuration) ---
# 在这里修改参数来自定义你的视频

# 文件路径
TEXT_FILE = "input.txt"
AUDIO_FILE = os.path.join("output", "audio.mp3")
VIDEO_FILE = os.path.join("output", "final_video.mp4")
FONT_FILE = "/System/Library/Fonts/STHeiti Medium.ttc" # 这是一个示例，请替换为您系统中的中文字体路径
#FONT_FILE = "C:/Windows/Fonts/simhei.ttf" # 这是一个示例，请替换为您系统中的中文字体路径
# 如果是macOS，可能是 "/System/Library/Fonts/STHeiti Medium.ttc"
# 如果没有，可以从网上下载一个 .ttf 字体文件放到 fonts/ 文件夹下，然后写 "fonts/your_font.ttf"

# 视频属性
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920 # 竖屏视频 (1080x1920)
VIDEO_FPS = 25
BACKGROUND_COLOR = (0, 0, 0)      # 黑色
TEXT_COLOR = (255, 255, 255)  # 白色
FONT_SIZE = 70
TEXT_PADDING = 50 # 文字距离屏幕左右两边的边距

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
        # 加载音频以获取时长
        audio_clip = AudioFileClip(audio_file)
        audio_duration = audio_clip.duration
        
        # 读取文本内容
        with open(text_file, 'r', encoding='utf-8') as f:
            text = f.read()

        # 创建背景
        background_clip = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT),
                                    color=BACKGROUND_COLOR,
                                    duration=audio_duration)

        # 创建文字剪辑
        # 我们需要一个足够大的画布来容纳所有文字
        text_clip = TextClip(text,
                             font=FONT_FILE,
                             fontsize=FONT_SIZE,
                             color=TEXT_COLOR,
                             size=(VIDEO_WIDTH - 2 * TEXT_PADDING, None), # 宽度固定，高度自适应
                             align='West')

        # 核心动画逻辑：计算滚动速度
        text_height = text_clip.h
        total_scroll_distance = text_height + VIDEO_HEIGHT
        scroll_speed = total_scroll_distance / audio_duration # 像素/秒

        # 定义动画函数
        def scroll_position(t):
            # t 是当前时间 (从0到audio_duration)
            y_pos = VIDEO_HEIGHT - (scroll_speed * t)
            # 水平居中
            x_pos = (VIDEO_WIDTH - text_clip.w) / 2
            return (x_pos, y_pos)

        # 将动画应用到文字剪辑上
        scrolling_text = text_clip.set_position(scroll_position).set_duration(audio_duration)

        # 合成最终视频
        final_video = CompositeVideoClip([background_clip, scrolling_text])
        final_video = final_video.set_audio(audio_clip)

        # 写入文件
        final_video.write_videofile(video_file, fps=VIDEO_FPS, codec='libx264')
        print(f"视频已成功创建: {video_file}")

    except Exception as e:
        print(f"创建视频时出错: {e}")


# --- 3. 主程序入口 (Main Execution) ---

if __name__ == '__main__':
    if create_audio_from_text(TEXT_FILE, AUDIO_FILE):
        create_scrolling_video(TEXT_FILE, AUDIO_FILE, VIDEO_FILE)