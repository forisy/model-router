"""控制器基类

提供控制器的通用功能和接口定义。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple, Union, List
from flask import request, jsonify, Response
from modules.core.container import get_service
from modules.middleware.common_middleware_chains import get_common_middleware_chains
from modules.utils.global_logger import get_logger


class BaseController(ABC):
    """控制器基类
    
    提供控制器的通用功能，包括：
    - 服务依赖注入
    - 请求数据验证
    - 响应格式化
    - 错误处理
    """
    
    def __init__(self):
        self.logger = get_logger(f'presentation.{self.__class__.__name__}')
        self._services = {}
        self.common_chains = get_common_middleware_chains()
    
    def get_service(self, service_name: str):
        """获取应用服务实例
        
        Args:
            service_name: 服务名称
            
        Returns:
            服务实例
        """
        if service_name not in self._services:
            self._services[service_name] = get_service(service_name)
        return self._services[service_name]
    
    def get_json_data(self) -> Optional[Dict[str, Any]]:
        """获取JSON请求数据（已弃用，建议使用中间件）
        
        Returns:
            请求数据字典，如果没有数据则返回None
        """
        self.logger.warning("get_json_data方法已弃用，建议使用中间件处理请求数据")
        return request.get_json()
    
    def validate_json_request(self, required_fields: Optional[list] = None) -> Dict[str, Any]:
        """验证JSON请求数据（已弃用，建议使用中间件）
        
        Args:
            required_fields: 必填字段列表
            
        Returns:
            请求数据字典
            
        Raises:
            ValueError: 当请求数据无效时
        """
        self.logger.warning("validate_json_request方法已弃用，建议使用中间件处理请求验证")
        data = request.get_json()
        if not data:
            raise ValueError("缺少请求数据")
        
        if required_fields:
            missing_fields = [field for field in required_fields if field not in data or not data[field]]
            if missing_fields:
                raise ValueError(f"缺少必填字段: {', '.join(missing_fields)}")
        
        return data
    
    def process_with_middleware(self, chain_name: str, required_fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """使用中间件处理请求
        
        Args:
            chain_name: 中间件链名称
            required_fields: 必填字段列表
            
        Returns:
            处理结果字典
        """
        return self.common_chains.execute_chain(chain_name, required_fields)
    
    def handle_middleware_result(self, result: Dict[str, Any]) -> Optional[Tuple[Dict[str, Any], int]]:
        """处理中间件执行结果
        
        Args:
            result: 中间件执行结果
            
        Returns:
            如果有错误返回错误响应，否则返回None
        """
        if not result['success']:
            return self.error_response(result['error'], result['status_code'])
        return None
    
    def success_response(self, data: Any = None, message: str = None, status_code: int = 200) -> Tuple[Any, int]:
        """创建成功响应（简化版，依赖响应中间件进行格式化）
        
        Args:
            data: 响应数据
            message: 响应消息（将通过中间件上下文传递）
            status_code: HTTP状态码
            
        Returns:
            响应元组 (原始数据, 状态码)
        """
        # 简化逻辑：直接返回原始数据，让响应中间件处理格式化
        # 如果有消息，将其包含在数据中，但不进行复杂的格式化
        if message and data is not None:
            if isinstance(data, dict):
                # 如果数据是字典且没有message字段，添加message
                if 'message' not in data:
                    result = data.copy()
                    result['message'] = message
                    return result, status_code
            else:
                # 如果数据不是字典，创建包含数据和消息的结构
                return {'data': data, 'message': message}, status_code
        
        return data, status_code
    
    def error_response(self, error: str, status_code: int = 400, details: Any = None) -> Tuple[Dict[str, Any], int]:
        """创建错误响应
        
        Args:
            error: 错误消息
            status_code: HTTP状态码
            details: 错误详情
            
        Returns:
            响应元组 (数据, 状态码)
        """
        response = {"error": error}
        if details:
            response['details'] = details
        
        return response, status_code
    
    def handle_request(self, handler_func, *args, **kwargs) -> Union[Response, Tuple[Dict[str, Any], int]]:
        """统一的请求处理包装器
        
        Args:
            handler_func: 处理函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            Flask响应
        """
        try:
            result = handler_func(*args, **kwargs)
            if isinstance(result, (Response, tuple)):
                return result
            return self.success_response(result)
        except ValueError as e:
            self.logger.warning(f"请求验证失败: {str(e)}")
            return jsonify(self.error_response(str(e), 400)[0]), 400
        except Exception as e:
            self.logger.error(f"请求处理异常: {str(e)}")
            return jsonify(self.error_response("内部服务器错误", 500)[0]), 500
    
    @abstractmethod
    def register_routes(self, blueprint):
        """注册路由
        
        Args:
            blueprint: Flask Blueprint实例
        """
        pass