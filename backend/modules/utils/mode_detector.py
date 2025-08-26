from .global_logger import get_logger
from typing import Dict, Any

logger = get_logger('utils.mode_detector')

def detect_mode_from_request(request_data: Dict[str, Any]) -> str:
    """
    通过分析请求参数自动识别模式
    
    :param request_data: 请求数据
    :return: 识别出的模式 ("standard" 或 "thinking")
    """
    # 检查请求数据是否存在
    if not request_data:
        return "standard"
        
    # 通过 enable_thinking 参数识别模式
    if request_data.get("enable_thinking", False):
        return "thinking"
    
    # 通过其他参数识别模式
    # 例如，检查是否启用了推理模式
    if request_data.get("reasoning", False) or request_data.get("deep_thinking", False):
        return "thinking"
        
    # 默认返回标准模式
    return "standard"