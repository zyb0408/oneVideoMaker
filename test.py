#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的集成测试脚本
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_imports():
    """测试模块导入"""
    print("🔍 测试模块导入...")
    
    try:
        from src.core.config_manager import config_manager
        print("✅ 配置管理器导入成功")
    except Exception as e:
        print(f"❌ 配置管理器导入失败: {e}")
        return False
    
    try:
        from src.core.story_generator import StoryGenerator
        print("✅ 故事生成器导入成功")
    except Exception as e:
        print(f"❌ 故事生成器导入失败: {e}")
        return False
    
    try:
        from src.core.tts_generator import TTSGenerator
        print("✅ TTS生成器导入成功")
    except Exception as e:
        print(f"❌ TTS生成器导入失败: {e}")
        return False
    
    try:
        from src.core.video_composer import VideoComposer
        print("✅ 视频合成器导入成功")
    except Exception as e:
        print(f"❌ 视频合成器导入失败: {e}")
        return False
    
    try:
        from src.core.history_manager import history_manager
        print("✅ 历史管理器导入成功")
    except Exception as e:
        print(f"❌ 历史管理器导入失败: {e}")
        return False
    
    return True

def test_config():
    """测试配置系统"""
    print("\n⚙️ 测试配置系统...")
    
    try:
        from src.core.config_manager import config_manager
        
        # 测试配置加载
        config_manager.load_config()
        print("✅ 配置加载成功")
        
        # 测试配置验证
        validation = config_manager.validate_config()
        if validation['errors']:
            print(f"⚠️ 配置存在错误: {validation['errors']}")
        else:
            print("✅ 配置验证通过")
        
        # 测试配置读取
        app_settings = config_manager.get_app_settings()
        print(f"✅ 应用设置读取成功: 窗口大小 {app_settings.get('window_width', 'N/A')}x{app_settings.get('window_height', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ 配置系统测试失败: {e}")
        return False

def test_directories():
    """测试目录结构"""
    print("\n📁 测试目录结构...")
    
    required_dirs = [
        "src/data/stories",
        "src/data/audio",
        "src/data/videos",
        "logs"
    ]
    
    all_exist = True
    for directory in required_dirs:
        dir_path = Path(directory)
        if dir_path.exists():
            print(f"✅ 目录存在: {directory}")
        else:
            print(f"❌ 目录不存在: {directory}")
            all_exist = False
    
    return all_exist

def test_dependencies():
    """测试依赖包"""
    print("\n📦 测试依赖包...")
    
    dependencies = [
        ("PySide6", "PySide6"),
        ("yaml", "PyYAML"),
        ("requests", "requests"),
        ("PIL", "Pillow"),
        ("pydub", "pydub")
    ]
    
    all_available = True
    for module, package in dependencies:
        try:
            __import__(module)
            print(f"✅ {package} 可用")
        except ImportError:
            print(f"❌ {package} 未安装")
            all_available = False
    
    # 检查可选依赖
    optional_deps = [
        ("edge_tts", "edge-tts"),
        ("gtts", "gTTS"),
        ("ffmpeg", "ffmpeg-python")
    ]
    
    for module, package in optional_deps:
        try:
            __import__(module)
            print(f"✅ {package} 可用（可选）")
        except ImportError:
            print(f"⚠️ {package} 未安装（可选）")
    
    return all_available

def test_file_operations():
    """测试文件操作"""
    print("\n📄 测试文件操作...")
    
    try:
        from src.utils.file_utils import FileUtils
        
        # 测试临时文件创建
        temp_file = FileUtils.create_temp_file(suffix=".txt", prefix="test_")
        if os.path.exists(temp_file):
            print("✅ 临时文件创建成功")
            
            # 测试文件删除
            if FileUtils.delete_file(temp_file):
                print("✅ 文件删除成功")
            else:
                print("❌ 文件删除失败")
        else:
            print("❌ 临时文件创建失败")
            return False
        
        # 测试目录创建
        test_dir = "temp_test_dir"
        if FileUtils.ensure_dir(test_dir):
            print("✅ 目录创建成功")
            
            # 清理测试目录
            if os.path.exists(test_dir):
                os.rmdir(test_dir)
        else:
            print("❌ 目录创建失败")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ 文件操作测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始一键视频生成器集成测试\n")
    print("=" * 50)
    
    tests = [
        ("模块导入", test_imports),
        ("配置系统", test_config),
        ("目录结构", test_directories),
        ("依赖包", test_dependencies),
        ("文件操作", test_file_operations)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {test_name}测试异常: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！项目可以正常运行。")
        return 0
    else:
        print("⚠️ 部分测试失败，请检查上述错误信息。")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)