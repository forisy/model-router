from enum import Enum
from typing import Union, Tuple, Dict, Any, Generator
import requests

class ResponseType(Enum):
    """响应类型枚举"""
    DICT = "dict"
    STREAM = "stream"
    HTTP_RESPONSE = "http_response"
    UNKNOWN = "unknown"

class ResponseClassifier:
    """响应分类器，用于识别响应类型"""
    
    @staticmethod
    def classify(response: Union[requests.Response, Tuple[Generator[bytes, None, None], str], Dict[str, Any]]) -> ResponseType:
        """分类响应类型"""
        if isinstance(response, dict):
            return ResponseType.DICT
        elif isinstance(response, tuple) and len(response) == 2 and isinstance(response[0], Generator):
            return ResponseType.STREAM
        elif isinstance(response, requests.Response):
            return ResponseType.HTTP_RESPONSE
        else:
            return ResponseType.UNKNOWN
    
    @staticmethod
    def is_sse_response(response: Union[requests.Response, Tuple[Generator[bytes, None, None], str], Dict[str, Any]]) -> bool:
        """判断是否为SSE响应"""
        content_type = ResponseClassifier._get_content_type(response)
        return 'text/event-stream' in content_type.lower()
    
    @staticmethod
    def _get_content_type(response) -> str:
        """获取响应的内容类型"""
        if isinstance(response, requests.Response):
            return response.headers.get('Content-Type', '')
        elif isinstance(response, tuple) and len(response) == 2:
            return response[1]  # 第二个元素是content_type
        else:
            return ''