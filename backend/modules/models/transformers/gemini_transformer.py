"""Google Gemini风格转换器

处理Google Gemini风格的API请求和响应转换。
"""

from typing import Dict, Any, List
from .base_transformer import BaseTransformer

class GeminiStyleTransformer(BaseTransformer):
    """Google Gemini风格转换器"""
    
    def request_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将Gemini风格的请求格式转换为内部标准格式
        
        Args:
            data: Gemini风格的请求数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的请求数据
        """
        # 将Gemini格式转换为内部标准格式
        transformed_data = {}
        
        # 转换contents为messages格式
        if "contents" in data:
            transformed_data["messages"] = self._reverse_transform_contents(data["contents"])
            
        # 转换generationConfig
        if "generationConfig" in data:
            config = data["generationConfig"]
            if "temperature" in config:
                transformed_data["temperature"] = config["temperature"]
            if "maxOutputTokens" in config:
                transformed_data["max_tokens"] = config["maxOutputTokens"]
            if "topP" in config:
                transformed_data["top_p"] = config["topP"]
            if "topK" in config:
                transformed_data["top_k"] = config["topK"]
            if "stopSequences" in config:
                transformed_data["stop"] = config["stopSequences"]
                
        # 转换安全设置
        if "safetySettings" in data:
            transformed_data["safety_settings"] = data["safetySettings"]
            
        return transformed_data
    
    def request_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为Gemini风格的请求格式
        
        Args:
            data: 内部标准格式的请求数据
            model_name: 模型名称
            
        Returns:
            Gemini风格的请求数据
        """
        transformed_data = {}
        
        # 转换contents格式
        if "messages" in data:
            transformed_data["contents"] = self._transform_contents(data["messages"])
            
        # 转换generationConfig
        generation_config = {}
        if "temperature" in data:
            generation_config["temperature"] = data["temperature"]
        if "max_tokens" in data:
            generation_config["maxOutputTokens"] = data["max_tokens"]
        if "top_p" in data:
            generation_config["topP"] = data["top_p"]
        if "top_k" in data:
            generation_config["topK"] = data["top_k"]
        if "stop" in data:
            generation_config["stopSequences"] = data["stop"]
            
        if generation_config:
            transformed_data["generationConfig"] = generation_config
            
        # 转换安全设置
        if "safety_settings" in data:
            transformed_data["safetySettings"] = data["safety_settings"]
            
        return transformed_data
    
    def _transform_contents(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换消息为contents格式"""
        contents = []
        for message in messages:
            content = {}
            # 转换角色
            role = message.get("role", "user")
            if role == "assistant":
                content["role"] = "model"
            elif role == "system":
                # Gemini没有系统消息，将其作为user消息处理
                content["role"] = "user"
            else:
                content["role"] = role
                
            # 转换内容
            if "content" in message:
                # 如果内容是字符串，转换为parts格式
                if isinstance(message["content"], str):
                    content["parts"] = [{"text": message["content"]}]
                # 如果内容已经是parts格式，直接使用
                elif isinstance(message["content"], list):
                    content["parts"] = message["content"]
                    
            contents.append(content)
            
        return contents
    
    def _reverse_transform_contents(self, contents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """将contents格式转换为messages格式"""
        messages = []
        for content in contents:
            message = {}
            # 转换角色
            role = content.get("role", "user")
            if role == "model":
                message["role"] = "assistant"
            else:
                message["role"] = role
                
            # 转换内容
            if "parts" in content:
                # 合并所有parts的文本
                text_parts = [part.get("text", "") for part in content["parts"] if "text" in part]
                message["content"] = "".join(text_parts)
            else:
                message["content"] = ""
                
            messages.append(message)
            
        return messages
    
    def _is_streaming_response(self, candidate: Dict[str, Any]) -> bool:
        """判断是否是流式响应
        
        Args:
            candidate: Gemini候选响应
            
        Returns:
            是否是流式响应
        """
        # 流式响应通常没有finishReason或者内容较短
        # 这里使用简单的启发式方法判断
        if "finishReason" not in candidate or candidate.get("finishReason") is None:
            return True
        
        # 如果内容很短，可能是流式响应的一部分
        if "content" in candidate and "parts" in candidate["content"]:
            total_content = "".join([part.get("text", "") for part in candidate["content"]["parts"] if "text" in part])
            if len(total_content) < 100:  # 启发式：短内容可能是流式
                return True
        
        return False
    
    def response_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将Gemini风格的响应格式转换为内部标准格式
        
        Args:
            data: Gemini风格的响应数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的响应数据
        """
        return self._gemini_response_to_internal(data, model_name)
    
    def response_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为Gemini风格的响应格式
        
        Args:
            data: 内部标准格式的响应数据
            model_name: 模型名称
            
        Returns:
            Gemini风格的响应数据
        """
        return self._internal_to_gemini_response(data, model_name)
    
    def _gemini_response_to_internal(self, response_data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将Gemini风格的响应格式转换为内部标准格式
        
        Args:
            response_data: Gemini风格的响应数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的响应数据
        """
        transformed_data = {
            "id": response_data.get("id", ""),
            "object": "chat.completion",
            "created": response_data.get("created", 0),
            "model": model_name,
            "choices": []
        }
        
        # 转换candidates为choices
        if "candidates" in response_data:
            choices = []
            for i, candidate in enumerate(response_data["candidates"]):
                # 检查是否是流式响应（通常流式响应的内容较短且为增量）
                is_streaming = self._is_streaming_response(candidate)
                
                if is_streaming:
                    # 流式响应格式
                    choice = {
                        "index": i,
                        "delta": {
                            "role": "assistant",
                            "content": ""
                        },
                        "finish_reason": candidate.get("finishReason")
                    }
                    
                    # 提取增量内容
                    if "content" in candidate:
                        content = candidate["content"]
                        if "parts" in content:
                            # 合并所有parts的文本
                            text_parts = [part.get("text", "") for part in content["parts"] if "text" in part]
                            choice["delta"]["content"] = "".join(text_parts)
                else:
                    # 完整响应格式
                    choice = {
                        "index": i,
                        "message": {
                            "role": "assistant",
                            "content": ""
                        },
                        "finish_reason": candidate.get("finishReason", "stop")
                    }
                    
                    # 提取完整内容
                    if "content" in candidate:
                        content = candidate["content"]
                        if "parts" in content:
                            # 合并所有parts的文本
                            text_parts = [part.get("text", "") for part in content["parts"] if "text" in part]
                            choice["message"]["content"] = "".join(text_parts)
                        
                choices.append(choice)
                
            transformed_data["choices"] = choices
            
        # 转换usageMetadata为usage
        if "usageMetadata" in response_data:
            usage_metadata = response_data["usageMetadata"]
            transformed_data["usage"] = {
                "prompt_tokens": usage_metadata.get("promptTokenCount", 0),
                "completion_tokens": usage_metadata.get("candidatesTokenCount", 0),
                "total_tokens": usage_metadata.get("totalTokenCount", 0)
            }
            
        return transformed_data
    
    def _internal_to_gemini_response(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为Gemini风格的响应格式
        
        Args:
            data: 内部标准格式的响应数据
            model_name: 模型名称
            
        Returns:
            Gemini风格的响应数据
        """
        # 将内部标准格式转换为Gemini格式
        transformed_data = {
            "id": data.get("id", ""),
            "created": data.get("created", 0)
        }
        
        # 转换choices为candidates
        if "choices" in data:
            candidates = []
            for choice in data["choices"]:
                candidate = {}
                
                # 处理完整响应格式 (message)
                if "message" in choice:
                    candidate = {
                        "finishReason": choice.get("finish_reason", "stop"),
                        "content": {
                            "parts": [{"text": choice["message"].get("content", "")}],
                            "role": "model"
                        }
                    }
                # 处理流式响应格式 (delta)
                elif "delta" in choice:
                    candidate = {
                        "finishReason": choice.get("finish_reason"),
                        "content": {
                            "parts": [{"text": choice["delta"].get("content", "")}],
                            "role": "model"
                        }
                    }
                    
                candidates.append(candidate)
            transformed_data["candidates"] = candidates
            
        # 转换usage为usageMetadata
        if "usage" in data:
            usage = data["usage"]
            transformed_data["usageMetadata"] = {
                "promptTokenCount": usage.get("prompt_tokens", 0),
                "candidatesTokenCount": usage.get("completion_tokens", 0),
                "totalTokenCount": usage.get("total_tokens", 0)
            }
            
        return transformed_data
    
    def get_endpoint_url(self, endpoint_url: str) -> str:
        """获取Gemini风格的API地址
        
        Args:
            endpoint_url: 原始地址
            
        Returns:
            转换后的地址
        """
        return '/models/{model}:generateContent'

