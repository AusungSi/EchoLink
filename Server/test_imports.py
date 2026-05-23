#!/usr/bin/env python3
"""
测试脚本：验证Flask应用的导入是否正常工作
"""
import sys
import os

# 添加项目路径到sys.path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def test_imports():
    """测试各个模块的导入"""
    
    print("Testing imports...")
    
    try:
        # 测试config模块
        print("1. Testing config module...")
        from flask_server.utils.config import EXPORT_FOLDER
        print("   ✓ Config module imported successfully")
        
        # 测试task_utils模块
        print("2. Testing task_utils module...")
        from flask_server.task_manage.task_utils import export_photos, export_csv
        print("   ✓ Task utils module imported successfully")
        
        # 测试task_api模块
        print("3. Testing task_api module...")
        from flask_server.task_manage.task_api import task_manage_bp
        print("   ✓ Task API module imported successfully")
        
        # 测试server_control模块
        print("4. Testing server_control module...")
        from flask_server.server_control.api import server_bp
        print("   ✓ Server control module imported successfully")
        
        print("\n✅ All imports successful!")
        return True
        
    except ImportError as e:
        print(f"\n❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    success = test_imports()
    if success:
        print("\n🎉 All modules can be imported correctly!")
        print("You can now try running the Flask app.")
    else:
        print("\n⚠️  There are still import issues that need to be resolved.")
    
    sys.exit(0 if success else 1)