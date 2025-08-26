"""Anthropic风格转换器

处理Anthropic风格的API请求和响应转换。
"""

from typing import Dict, Any, List
from .base_transformer import BaseTransformer

class AnthropicStyleTransformer(BaseTransformer):
    """Anthropic风格转换器"""
    
    def request_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将Anthropic风格的请求格式转换为内部标准格式
        
        Args:
            data: Anthropic风格的请求数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的请求数据
        """
        # Anthropic请求格式转换为内部标准格式
        transformed_data = {}
        
        # 映射基本参数
        if "model" in data:
            transformed_data["model"] = data["model"]
            
        if "system" in data:
            transformed_data["system"] = data["system"]
            
        # 转换messages格式
        if "messages" in data:
            transformed_data["messages"] = self._reverse_transform_messages(data["messages"])
            
        # 转换流式参数
        if "stream" in data:
            transformed_data["stream"] = data["stream"]
            
        # 处理temperature等参数
        for param in ["temperature", "top_p", "top_k"]:
            if param in data:
                transformed_data[param] = data[param]
                
        # 处理Anthropic特有的参数名
        if "max_tokens_to_sample" in data:
            transformed_data["max_tokens"] = data["max_tokens_to_sample"]
        elif "max_tokens" in data:
            transformed_data["max_tokens"] = data["max_tokens"]
            
        if "stop" in data:
            transformed_data["stop_sequences"] = data["stop"]
                
        return transformed_data
    
    def request_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为Anthropic风格的请求格式
        
        Args:
            data: 内部标准格式的请求数据
            model_name: 模型名称
            
        Returns:
            Anthropic风格的请求数据
        """
        transformed_data = {}
        
        # 映射基本参数
        if "model" in data:
            # 从模型名称中提取实际的模型ID（去除提供商前缀）
            actual_model_name = data["model"].split("/", 1)[1] if "/" in data["model"] else data["model"]
            transformed_data["model"] = actual_model_name
            
        if "system" in data:
            transformed_data["system"] = data["system"]
            
        # 转换messages格式
        if "messages" in data:
            transformed_data["messages"] = self._transform_messages(data["messages"])
            
        # 转换流式参数
        if "stream" in data:
            transformed_data["stream"] = data["stream"]
            
        # 处理temperature等参数
        for param in ["temperature", "max_tokens", "top_p", "top_k", "stop_sequences"]:
            if param in data:
                # Anthropic使用不同的参数名
                anthropic_param = param
                if param == "max_tokens":
                    anthropic_param = "max_tokens_to_sample"
                elif param == "stop_sequences":
                    anthropic_param = "stop"
                    
                transformed_data[anthropic_param] = data[param]
                
        return transformed_data
        
    def response_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将Anthropic风格的响应格式转换为内部标准格式
        
        Args:
            data: Anthropic风格的响应数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的响应数据
        """
        transformed_data = {}
        
        # 映射基本字段
        if "id" in data:
            transformed_data["id"] = data["id"]
            
        if "type" in data:
            transformed_data["object"] = data["type"]
            
        # 处理完整响应或流式响应
        if "role" in data:
            # 检查是否是流式响应（通常流式响应会有部分内容）
            if "delta" in data or ("content" in data and isinstance(data["content"], str)):
                # 流式响应格式
                transformed_data["choices"] = [{
                    "index": 0,
                    "delta": {
                        "role": data["role"],
                        "content": data.get("content", "")
                    },
                    "finish_reason": data.get("stop_reason")
                }]
            else:
                # 完整响应格式
                transformed_data["choices"] = [{
                    "index": 0,
                    "message": {
                        "role": data["role"],
                        "content": data.get("content", [])
                    },
                    "finish_reason": data.get("stop_reason")
                }]
            
        # 转换usage字段
        if "usage" in data:
            usage = data["usage"]
            transformed_data["usage"] = {
                "prompt_tokens": usage.get("input_tokens", 0),
                "completion_tokens": usage.get("output_tokens", 0),
                "total_tokens": (usage.get("input_tokens", 0) + usage.get("output_tokens", 0))
            }
            
        return transformed_data
    
    def response_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为Anthropic风格的响应格式
        
        Args:
            data: 内部标准格式的响应数据
            model_name: 模型名称
            
        Returns:
            Anthropic风格的响应数据
        """
        transformed_data = {}
        
        # 映射基本字段
        if "id" in data:
            transformed_data["id"] = data["id"]
            
        if "object" in data:
            transformed_data["type"] = data["object"]
            
        # 转换choices为Anthropic格式
        if "choices" in data and data["choices"]:
            choice = data["choices"][0]
            # 处理完整响应格式 (message)
            if "message" in choice:
                message = choice["message"]
                transformed_data["role"] = message.get("role", "assistant")
                transformed_data["content"] = message.get("content", [])
            # 处理流式响应格式 (delta)
            elif "delta" in choice:
                delta = choice["delta"]
                if "role" in delta:
                    transformed_data["role"] = delta["role"]
                if "content" in delta:
                    transformed_data["content"] = delta["content"]
                
            if "finish_reason" in choice:
                transformed_data["stop_reason"] = choice["finish_reason"]
            
        # 转换usage字段
        if "usage" in data:
            usage = data["usage"]
            transformed_data["usage"] = {
                "input_tokens": usage.get("prompt_tokens", 0),
                "output_tokens": usage.get("completion_tokens", 0)
            }
            
        return transformed_data
    
    def _transform_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换消息格式（内部格式 -> Anthropic格式）"""
        transformed_messages = []
        for message in messages:
            transformed_message = message.copy()
            # Anthropic使用"assistant"而不是"model"
            if transformed_message.get("role") == "model":
                transformed_message["role"] = "assistant"
            transformed_messages.append(transformed_message)
        return transformed_messages
        
    def _reverse_transform_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """反向转换消息格式（Anthropic格式 -> 内部格式）"""
        transformed_messages = []
        for message in messages:
            transformed_message = message.copy()
            # 内部格式可能使用"model"而不是"assistant"
            # 这里保持原样，因为内部格式通常使用"assistant"
            transformed_messages.append(transformed_message)
        return transformed_messages
    

    
    def get_endpoint_url(self, endpoint_url: str) -> str:
        """获取Anthropic风格的API地址
        
        Args:
            endpoint_url: 原始地址
            
        Returns:
            转换后的地址
        """
        return '/messages'

