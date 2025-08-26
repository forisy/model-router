import json
from modules.utils.global_logger import get_logger
from sqlalchemy import Column, String, Integer, DateTime, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime, timedelta
from collections import defaultdict

logger = get_logger('models.virtual_model_error_tracker')

Base = declarative_base()

class VirtualModelErrorRecord(Base):
    __tablename__ = 'virtual_model_error_records'
    id = Column(String, primary_key=True)  # 记录ID
    virtual_model_id = Column(String, nullable=False)  # 虚拟模型ID
    actual_model_id = Column(String, nullable=False)  # 实际模型ID
    status_code = Column(Integer, nullable=False)  # 错误状态码
    error_message = Column(String, nullable=True)  # 错误消息
    timestamp = Column(DateTime, default=datetime.utcnow)  # 时间戳

    def __repr__(self):
        return f"<VirtualModelErrorRecord(virtual_model='{self.virtual_model_id}', actual_model='{self.actual_model_id}', status_code={self.status_code})>"

class VirtualModelErrorTracker:
    def __init__(self, engine):
        self.engine = engine
        Base.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine)
        logger.info("VirtualModelErrorTracker initialized")
        
    def record_error(self, virtual_model_id: str, actual_model_id: str, status_code: int, error_message: str = ""):
        """
        记录虚拟模型中实际模型的错误
        
        :param virtual_model_id: 虚拟模型ID
        :param actual_model_id: 实际模型ID
        :param status_code: 错误状态码
        :param error_message: 错误消息
        """
        session = self.Session()
        try:
            import uuid
            record_id = str(uuid.uuid4())
            new_record = VirtualModelErrorRecord(
                id=record_id,
                virtual_model_id=virtual_model_id,
                actual_model_id=actual_model_id,
                status_code=status_code,
                error_message=error_message
            )
            session.add(new_record)
            session.commit()
            logger.info(f"记录虚拟模型错误: 虚拟模型={virtual_model_id}, 实际模型={actual_model_id}, 状态码={status_code}")
        except Exception as e:
            session.rollback()
            logger.error(f"记录虚拟模型错误失败: {str(e)}")
            raise
        finally:
            session.close()
            
    def get_recent_errors(self, virtual_model_id: str, actual_model_id: str = None, hours: int = 24):
        """
        获取最近的错误记录
        
        :param virtual_model_id: 虚拟模型ID
        :param actual_model_id: 实际模型ID（可选）
        :param hours: 查询最近多少小时的记录
        :return: 错误记录列表
        """
        session = self.Session()
        try:
            # 计算时间范围
            time_threshold = datetime.utcnow() - timedelta(hours=hours)
            
            # 构建查询
            query = session.query(VirtualModelErrorRecord).filter(
                VirtualModelErrorRecord.virtual_model_id == virtual_model_id,
                VirtualModelErrorRecord.timestamp >= time_threshold
            )
            
            # 如果指定了实际模型ID，则添加过滤条件
            if actual_model_id:
                query = query.filter(VirtualModelErrorRecord.actual_model_id == actual_model_id)
                
            records = query.all()
            
            # 转换为字典列表
            result = []
            for record in records:
                result.append({
                    "id": record.id,
                    "virtual_model_id": record.virtual_model_id,
                    "actual_model_id": record.actual_model_id,
                    "status_code": record.status_code,
                    "error_message": record.error_message,
                    "timestamp": record.timestamp.isoformat() if record.timestamp else None
                })
                
            return result
        except Exception as e:
            logger.error(f"获取虚拟模型错误记录失败: {str(e)}")
            raise
        finally:
            session.close()
            
    def get_error_stats(self, virtual_model_id: str, hours: int = 24):
        """
        获取错误统计信息
        
        :param virtual_model_id: 虚拟模型ID
        :param hours: 查询最近多少小时的记录
        :return: 按实际模型分组的错误统计
        """
        session = self.Session()
        try:
            # 计算时间范围
            time_threshold = datetime.utcnow() - timedelta(hours=hours)
            
            # 查询记录
            records = session.query(VirtualModelErrorRecord).filter(
                VirtualModelErrorRecord.virtual_model_id == virtual_model_id,
                VirtualModelErrorRecord.timestamp >= time_threshold
            ).all()
            
            # 统计错误
            error_stats = defaultdict(lambda: defaultdict(int))
            for record in records:
                error_stats[record.actual_model_id][record.status_code] += 1
                
            # 转换为普通字典
            result = {}
            for model_id, status_codes in error_stats.items():
                result[model_id] = dict(status_codes)
                
            return result
        except Exception as e:
            logger.error(f"获取虚拟模型错误统计失败: {str(e)}")
            raise
        finally:
            session.close()
            
    def should_exclude_model(self, virtual_model_id: str, actual_model_id: str, hours: int = 24, error_threshold: int = 3):
        """
        判断是否应该排除某个实际模型
        
        :param virtual_model_id: 虚拟模型ID
        :param actual_model_id: 实际模型ID
        :param hours: 查询最近多少小时的记录
        :param error_threshold: 错误阈值
        :return: True表示应该排除，False表示不应该排除
        """
        try:
            # 获取最近的错误记录
            recent_errors = self.get_recent_errors(virtual_model_id, actual_model_id, hours)
            
            # 如果错误次数超过阈值，则排除该模型
            if len(recent_errors) >= error_threshold:
                logger.info(f"实际模型 {actual_model_id} 在虚拟模型 {virtual_model_id} 中的错误次数超过阈值 {error_threshold}，建议排除")
                return True
                
            return False
        except Exception as e:
            logger.error(f"判断是否排除模型失败: {str(e)}")
            # 出错时默认不排除
            return False