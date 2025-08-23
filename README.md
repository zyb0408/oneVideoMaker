# 一键视频生成器 (OneWordVideoMaker)

一个基于AI技术的一键视频生成工具，支持故事生成、语音合成和视频制作。

## 🎯 功能特性

### 📝 故事生成
- 支持多个大模型提供商（DeepSeek、SiliconFlow等）
- 内置提示词模板（儿童故事、科幻故事、励志故事）
- 流式输出显示生成过程
- 自动重试机制和错误处理
- 故事保存为txt格式

### 🔊 语音生成
- 支持Edge-TTS和gTTS两种TTS服务
- Edge-TTS支持多种中文声音和参数调节
- gTTS支持多语言和慢速播放
- 音频预览和格式转换
- 支持从故事文件直接导入文本

### 🎬 视频合成
- 支持PNG、JPG、GIF格式的背景图片
- 多图片轮播和切换效果
- 文字样式完全可定制（字体、颜色、位置、动画）
- 支持1080p、4K等多种分辨率
- 多种编码格式可选（H.264、H.265等）
- 视频预览和保存功能

### ⚙️ 配置管理
- YAML格式配置文件
- 可视化配置界面
- 支持自定义大模型提供商
- 配置导入/导出功能
- 配置验证和错误提示

### 📚 历史记录
- 自动保存生成历史
- 按类型和时间过滤
- 搜索和统计功能
- 历史记录导出
- 无效记录清理

## 🛠️ 技术栈

- **GUI框架**: PySide6
- **视频处理**: FFmpeg
- **HTTP请求**: requests
- **配置管理**: PyYAML
- **异步处理**: asyncio + QThread
- **音频处理**: pydub
- **TTS服务**: edge-tts, gTTS
- **图像处理**: Pillow

## 📦 安装

### 1. 环境要求
- Python 3.8+
- FFmpeg（用于视频处理）

### 2. 安装依赖

#### 使用uv包管理器（推荐）
```bash
# 如果您正在使用uv
uv add PySide6 PySide6-Addons ffmpeg-python requests PyYAML pydub edge-tts gTTS aiohttp Pillow
```

#### 使用pip
```bash
pip install -r requirements.txt
```

#### 自动安装脚本
```bash
python install.py
```

### 3. 安装FFmpeg
**Windows:**
- 下载FFmpeg并添加到PATH环境变量

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt update
sudo apt install ffmpeg
```

## 🚀 快速开始

### 1. 运行程序

#### 使用uv
```bash
uv run python main.py
```

#### 使用标准Python
```bash
python main.py
```

#### 快速测试
```bash
# 测试所有模块是否正常
uv run python quick_test.py
```

### 2. 配置设置
1. 打开"配置"选项卡
2. 配置大模型API（DeepSeek或SiliconFlow）
3. 选择TTS提供商设置
4. 调整视频和文字样式参数
5. 点击"保存配置"

### 3. 生成视频
1. **故事生成**：选择模板，输入主题，生成故事
2. **语音生成**：导入故事文本，选择声音参数，生成音频
3. **视频合成**：添加背景图片，配置样式，生成视频

## 📁 项目结构

```
OneWordVideoMaker/
├── main.py                 # 主程序入口
├── config.yaml            # 配置文件
├── requirements.txt        # 依赖列表
├── test.py                # 测试脚本
├── src/
│   ├── core/              # 核心业务模块
│   │   ├── config_manager.py      # 配置管理
│   │   ├── story_generator.py     # 故事生成
│   │   ├── tts_generator.py       # TTS语音生成
│   │   ├── video_composer.py      # 视频合成
│   │   └── history_manager.py     # 历史记录
│   ├── gui/               # GUI界面模块
│   │   ├── main_window.py         # 主窗口
│   │   ├── story_tab.py           # 故事生成选项卡
│   │   ├── tts_tab.py             # TTS选项卡
│   │   ├── video_tab.py           # 视频合成选项卡
│   │   └── config_tab.py          # 配置选项卡
│   ├── utils/             # 工具模块
│   │   ├── logger.py              # 日志工具
│   │   ├── async_worker.py        # 异步处理
│   │   └── file_utils.py          # 文件工具
│   └── data/              # 数据存储
│       ├── stories/       # 生成的故事
│       ├── audio/         # 生成的音频
│       ├── videos/        # 生成的视频
│       └── history.json   # 历史记录
└── logs/                  # 日志文件
```

## ⚙️ 配置说明

### config.yaml 主要配置项：

```yaml
# 大模型配置
llm_providers:
  deepseek:
    api_url: "https://api.deepseek.com/v1/chat/completions"
    api_key: "your_api_key"
    model: "deepseek-chat"

# TTS配置
tts_providers:
  edge_tts:
    voice: "zh-CN-XiaoxiaoNeural"
    rate: "+0%"
    pitch: "+0Hz"

# 视频设置
video_settings:
  resolution: "1080p"
  codec: "H.264"
  framerate: 30

# 文字样式
text_style:
  font_family: "Microsoft YaHei"
  font_size: 32
  font_color: "#FFFFFF"
  position: "bottom"
  animation: "fade_in"
```

## 🧪 测试

运行集成测试：
```bash
python test.py
```

测试内容包括：
- 模块导入测试
- 配置系统测试
- 目录结构检查
- 依赖包验证
- 文件操作测试

## 📝 使用说明

### 故事生成
1. 选择提示词模板（儿童故事/科幻故事/励志故事）
2. 输入故事主题或关键词
3. 可选：添加自定义提示词
4. 调整生成参数（长度、创意程度）
5. 点击"生成故事"
6. 观看流式输出过程
7. 保存生成的故事

### 语音生成
1. 导入故事文本或手动输入
2. 选择TTS提供商（Edge-TTS/gTTS）
3. 配置语音参数（声音、语速、音调等）
4. 点击"生成语音"
5. 预览播放音频
6. 保存音频文件

### 视频合成
1. 加载故事文本
2. 选择音频文件
3. 添加背景图片（支持多张）
4. 配置视频设置（分辨率、编码、帧率）
5. 设置文字样式（字体、大小、颜色、位置、动画）
6. 点击"生成视频"
7. 观看进度条
8. 预览和保存视频

## 🔧 故障排除

### 常见问题

1. **FFmpeg未找到**
   - 确保FFmpeg已安装并添加到PATH
   - Windows用户需要下载FFmpeg并配置环境变量

2. **API调用失败**
   - 检查API Key是否正确
   - 确认网络连接正常
   - 查看日志文件了解详细错误

3. **TTS生成失败**
   - 检查文本长度是否超过限制
   - 确认TTS服务可用性
   - 尝试切换不同的TTS提供商

4. **视频合成失败**
   - 检查图片文件是否损坏
   - 确认音频文件格式支持
   - 查看磁盘空间是否足够

### 日志查看
- 日志文件位于 `logs/` 目录
- 包含详细的错误信息和调试日志
- 可通过菜单"工具 -> 查看日志"打开

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📞 支持

如有问题，请：
1. 查看本文档的故障排除部分
2. 检查日志文件
3. 提交 Issue 并附上详细信息

---

**享受一键视频生成的乐趣！** 🎉