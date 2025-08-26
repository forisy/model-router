import jwt
from modules.utils.global_logger import get_logger
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import os

logger = get_logger('auth.jwt_handler')

class JWTHandler:
    def __init__(self):
        # 从环境变量获取密钥，如果没有则使用默认值
        self.secret_key = os.getenv('JWT_SECRET_KEY', 'model-router-default-secret-key')
        self.algorithm = 'HS256'
        self.access_token_expire_minutes = int(os.getenv('ACCESS_TOKEN_EXPIRE_MINUTES', '30'))
        self.refresh_token_expire_days = int(os.getenv('REFRESH_TOKEN_EXPIRE_DAYS', '7'))
        
    def create_access_token(self, data: Dict[str, Any]) -> str:
        """创建访问令牌"""
        to_encode = data.copy()
        
        # 设置过期时间
        expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        to_encode.update({"exp": expire, "type": "access"})
        
        # 生成JWT令牌
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        logger.debug(f"创建访问令牌，过期时间: {expire}")
        
        return encoded_jwt
        
    def create_refresh_token(self, data: Dict[str, Any]) -> str:
        """创建刷新令牌"""
        to_encode = data.copy()
        
        # 设置过期时间
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)
        to_encode.update({"exp": expire, "type": "refresh"})
        
        # 生成JWT令牌
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        logger.debug(f"创建刷新令牌，过期时间: {expire}")
        
        return encoded_jwt
        
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """验证令牌"""
        try:
            # 解码JWT令牌
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # 检查令牌类型
            token_type = payload.get("type")
            if not token_type:
                logger.warning("令牌缺少类型信息")
                return None
                
            # 检查过期时间
            expire = payload.get("exp")
            if not expire or datetime.utcfromtimestamp(expire) < datetime.utcnow():
                logger.warning("令牌已过期")
                return None
                
            logger.debug(f"令牌验证成功，类型: {token_type}")
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("令牌已过期")
            return None
        except jwt.InvalidTokenError as e:
            logger.error(f"无效令牌: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"令牌验证失败: {str(e)}")
            return None
            
    def refresh_access_token(self, refresh_token: str) -> Optional[str]:
        """使用刷新令牌获取新的访问令牌"""
        payload = self.verify_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            logger.warning("无效的刷新令牌")
            return None
            
        # 移除过期时间和类型信息，创建新的访问令牌
        data = {key: value for key, value in payload.items() if key not in ["exp", "type"]}
        return self.create_access_token(data)