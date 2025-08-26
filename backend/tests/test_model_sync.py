import sys
import os

# 添加项目路径到 Python 路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from modules.models.manager import ModelManager
from modules.models.sync import ModelSyncService

def test_model_sync():
    """测试模型同步功能"""
    try:
        # 创建模型管理器
        model_manager = ModelManager()
        
        # 创建模型同步服务
        sync_service = ModelSyncService(model_manager)
        
        # 尝试同步模型
        print("开始同步模型...")
        sync_service.sync_models()
        print("模型同步完成")
        
    except Exception as e:
        print(f"模型同步失败: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_model_sync()