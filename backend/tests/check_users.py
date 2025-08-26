import os
import sys
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from modules.core.onion.infrastructure.repositories import UserModel as User
from modules.utils.path_manager import path_manager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('check_users')

def check_users():
    """检查数据库中的用户"""
    try:
        # 获取数据库路径
        db_path = f'sqlite:///{path_manager.db_path}'
        logger.info(f"连接到数据库: {db_path}")
        
        # 创建数据库引擎
        engine = create_engine(db_path)
        
        # 创建会话
        Session = sessionmaker(bind=engine)
        session = Session()
        
        # 查询所有用户
        users = session.query(User).all()
        
        if not users:
            logger.info("数据库中没有用户")
            return
            
        logger.info(f"找到 {len(users)} 个用户:")
        for user in users:
            logger.info(f"  ID: {user.id}")
            logger.info(f"  用户名: {user.username}")
            logger.info(f"  邮箱: {user.email}")
            logger.info(f"  密码哈希: {user.password_hash}")
            logger.info(f"  盐值: {user.salt}")
            logger.info(f"  是否激活: {user.is_active}")
            logger.info(f"  是否管理员: {user.is_admin}")
            logger.info(f"  创建时间: {user.created_at}")
            logger.info(f"  最后登录: {user.last_login}")
            logger.info("---")
        
        session.close()
        
    except Exception as e:
        logger.error(f"检查用户失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    check_users()