import json
from modules.utils.global_logger import get_logger
from typing import Dict, Any, Optional

logger = get_logger('models.usage_extractor')

class UsageDataExtractor:
    """用量数据提取器"""
    
    @staticmethod
    def extract_usage_data_from_dict(response_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """从字典响应中提取用量数据"""
        if not isinstance(response_data, dict):
            return None
            
        usage_data = response_data.get('usage', {})
        # 确保usage_data是字典类型
        if not isinstance(usage_data, dict):
            logger.debug(f"usage_data不是字典类型: {type(usage_data)}")
            return None
            
        # 处理嵌套的cached_tokens（在prompt_tokens_details中）
        if 'prompt_tokens_details' in usage_data:
            prompt_tokens_details = usage_data['prompt_tokens_details']
            if prompt_tokens_details is not None and isinstance(prompt_tokens_details, dict) and 'cached_tokens' in prompt_tokens_details:
                usage_data['cached_tokens'] = prompt_tokens_details['cached_tokens']
                
        # 处理嵌套的reasoning_tokens（在completion_tokens_details中）
        if 'completion_tokens_details' in usage_data:
            completion_tokens_details = usage_data['completion_tokens_details']
            if completion_tokens_details is not None and isinstance(completion_tokens_details, dict) and 'reasoning_tokens' in completion_tokens_details:
                usage_data['reasoning_tokens'] = completion_tokens_details['reasoning_tokens']
                
        return usage_data
    
    @staticmethod
    def extract_usage_data_from_sse_chunk(chunk: bytes) -> Optional[Dict[str, Any]]:
        """从SSE数据块中提取用量数据"""
        try:
            # 检查chunk是否为None或空
            if not chunk:
                return None
                
            if chunk.startswith(b'data:'):
                data_content = chunk[5:].strip().decode('utf-8')
                if data_content and data_content != '[DONE]':
                    json_data = json.loads(data_content)
                    if 'usage' in json_data:
                        usage_data = json_data['usage']
                        # 确保usage_data是字典类型
                        if not isinstance(usage_data, dict):
                            return usage_data
                        
                        # 处理嵌套的cached_tokens（在prompt_tokens_details中）
                        if 'prompt_tokens_details' in usage_data:
                            prompt_tokens_details = usage_data['prompt_tokens_details']
                            if prompt_tokens_details is not None and isinstance(prompt_tokens_details, dict) and 'cached_tokens' in prompt_tokens_details:
                                usage_data['cached_tokens'] = prompt_tokens_details['cached_tokens']
                        # 处理嵌套的reasoning_tokens（在completion_tokens_details中）
                        if 'completion_tokens_details' in usage_data:
                            completion_tokens_details = usage_data['completion_tokens_details']
                            if completion_tokens_details is not None and isinstance(completion_tokens_details, dict) and 'reasoning_tokens' in completion_tokens_details:
                                usage_data['reasoning_tokens'] = completion_tokens_details['reasoning_tokens']
                        return usage_data
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.debug(f"解析SSE数据块中的用量数据时出错: {str(e)}")
        except Exception as e:
            logger.debug(f"提取SSE数据块中的用量数据时出错: {str(e)}")
            # 打印完整的异常信息以便调试
            import traceback
            logger.debug(f"完整异常信息: {traceback.format_exc()}")
        return None
    
    @staticmethod
    def extract_usage_data_from_json_string(json_string: str) -> Optional[Dict[str, Any]]:
        """从JSON字符串中提取用量数据"""
        try:
            json_data = json.loads(json_string)
            return UsageDataExtractor.extract_usage_data_from_dict(json_data)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.debug(f"解析JSON字符串中的用量数据时出错: {str(e)}")
        except Exception as e:
            logger.debug(f"提取JSON字符串中的用量数据时出错: {str(e)}")
        return None