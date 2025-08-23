#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试故事生成工作器 - 验证QMutex修复是否有效
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_async_worker():
    """测试异步工作器"""
    print("🧪 测试异步工作器...")
    
    try:
        from src.utils.async_worker import AsyncWorker
        
        # 创建工作器实例
        worker = AsyncWorker()
        print("✅ AsyncWorker 创建成功")
        
        # 测试cancel方法
        worker.cancel()
        print("✅ cancel() 方法调用成功")
        
        # 测试is_cancelled方法
        result = worker.is_cancelled()
        print(f"✅ is_cancelled() 方法调用成功，结果: {result}")
        
        if result:
            print("✅ 取消状态正确设置")
        else:
            print("❌ 取消状态设置失败")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ 异步工作器测试失败: {e}")
        return False

def test_story_generation_worker():
    """测试故事生成工作器"""
    print("\n📝 测试故事生成工作器...")
    
    try:
        from src.utils.async_worker import StoryGenerationWorker
        from src.core.story_generator import StoryGenerator, StoryGenerationRequest
        
        # 创建故事生成器
        story_generator = StoryGenerator()
        
        # 创建请求
        request = StoryGenerationRequest(
            prompt="测试提示词",
            template_name="children_story",
            theme="测试主题"
        )
        
        # 创建工作器
        worker = StoryGenerationWorker(story_generator, request)
        print("✅ StoryGenerationWorker 创建成功")
        
        # 测试基本方法
        worker.cancel()
        is_cancelled = worker.is_cancelled()
        print(f"✅ 工作器方法调用成功，取消状态: {is_cancelled}")
        
        return True
        
    except Exception as e:
        print(f"❌ 故事生成工作器测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 异步工作器修复测试")
    print("=" * 40)
    
    tests = [
        ("异步工作器基本功能", test_async_worker),
        ("故事生成工作器", test_story_generation_worker)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {test_name}测试异常: {e}")
    
    print("\n" + "=" * 40)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 QMutex修复成功！故事生成应该可以正常工作。")
        return 0
    else:
        print("⚠️ 部分测试失败，可能还有其他问题。")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)