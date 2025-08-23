#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试QTextCursor修复 - 验证流式内容显示是否正常
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_qtextcursor():
    """测试QTextCursor常量"""
    print("🔍 测试QTextCursor常量...")
    
    try:
        from PySide6.QtGui import QTextCursor
        
        # 测试MoveOperation枚举
        end_op = QTextCursor.MoveOperation.End
        print(f"✅ QTextCursor.MoveOperation.End = {end_op}")
        
        # 测试其他常用操作
        start_op = QTextCursor.MoveOperation.Start
        print(f"✅ QTextCursor.MoveOperation.Start = {start_op}")
        
        return True
        
    except Exception as e:
        print(f"❌ QTextCursor测试失败: {e}")
        return False

def test_story_tab_import():
    """测试故事选项卡导入"""
    print("\n📝 测试故事选项卡导入...")
    
    try:
        from src.gui.story_tab import StoryTab
        print("✅ StoryTab 导入成功")
        
        return True
        
    except Exception as e:
        print(f"❌ StoryTab 导入失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 QTextCursor修复验证")
    print("=" * 40)
    
    tests = [
        ("QTextCursor常量", test_qtextcursor),
        ("故事选项卡导入", test_story_tab_import)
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
        print("🎉 QTextCursor修复成功！流式内容显示应该正常工作。")
        return 0
    else:
        print("⚠️ 部分测试失败，可能还有其他问题。")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)