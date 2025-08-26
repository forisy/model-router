import hashlib
import sys
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from modules.core.onion.infrastructure.repositories import UserModel as User
from modules.utils.path_manager import path_manager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('verify_password')

def verify_password(username, password):
    """验证用户密码"""
    try:
        # 获取数据库路径
        db_path = f'sqlite:///{path_manager.db_path}'
        logger.info(f"连接到数据库: {db_path}")
        
        # 创建数据库引擎
        engine = create_engine(db_path)
        
        # 创建会话
        Session = sessionmaker(bind=engine)
        session = Session()
        
        # 查找用户
        user = session.query(User).filter_by(username=username).first()
        session.close()
        
        if not user:
            logger.error(f"用户 {username} 不存在")
            return False
            
        logger.info(f"找到用户: {user.username}")
        logger.info(f"用户盐值: {user.salt}")
        logger.info(f"用户密码哈希: {user.password_hash}")
        
        # 计算输入密码的哈希值
        password_hash = hashlib.sha256((password + user.salt).encode('utf-8')).hexdigest()
        logger.info(f"输入密码的哈希值: {password_hash}")
        
        # 比较哈希值
        if password_hash == user.password_hash:
            logger.info("密码验证成功!")
            return True
        else:
            logger.error("密码验证失败!")
            return False
        
    except Exception as e:
        logger.error(f"验证密码失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("用法: python verify_password.py <用户名> <密码>")
        sys.exit(1)
        
    username = sys.argv[1]
    password = sys.argv[2]
    verify_password(username, password)