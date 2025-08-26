import os
import sys
import logging

# 将项目根目录添加到Python路径中
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# 设置环境变量，确保使用正确的数据目录
os.environ['DATA_DIR'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data'))

from sqlalchemy import create_engine
from modules.utils.path_manager import path_manager
from modules.core.service_factory import service_factory
from modules.core.container import get_service

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('init_admin')

def admin_user_exists(user_app_service):
    """检查是否已存在管理员用户"""
    try:
        # 获取所有用户并检查是否有管理员
        all_users = user_app_service.get_all_users(limit=100, offset=0)
        users = all_users.get('users', [])
        for user in users:
            if user.get('is_admin', False):
                return True
        return False
    except Exception as e:
        logger.warning(f"检查管理员用户时出错: {str(e)}")
        # 如果检查失败，继续创建用户以确保系统可以正常运行
        return False

def create_default_admin():
    """创建默认管理员用户"""
    try:
        # 初始化服务工厂
        if not service_factory.is_initialized():
            db_path = f'sqlite:///{path_manager.db_path}'
            service_factory.initialize_services(db_path)
        
        # 获取用户应用服务
        user_app_service = get_service('user_application_service')
        
        # 从环境变量获取管理员凭据
        admin_username = os.getenv('DEFAULT_ADMIN_USERNAME', 'admin')
        admin_email = os.getenv('DEFAULT_ADMIN_EMAIL', 'admin@example.com')
        admin_password = os.getenv('DEFAULT_ADMIN_PASSWORD', 'admin123')
        
        # 检查用户是否已存在
        existing_user = user_app_service.get_user_by_username(admin_username)
        if existing_user:
            logger.info(f"用户 {admin_username} 已存在，跳过创建默认管理员")
            return
        
        # 创建管理员用户
        logger.info(f"创建默认管理员用户: {admin_username}")
        user = user_app_service.create_user(
            username=admin_username,
            email=admin_email,
            password=admin_password,
            is_admin=True
        )
        
        logger.info(f"默认管理员用户创建成功: {user['username']}")
        
    except Exception as e:
        logger.error(f"创建默认管理员用户失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    create_default_admin()