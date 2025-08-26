#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用量记录功能测试
"""

import sys
import os
# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from modules.utils.global_logger import get_logger
from modules.models.usage_extractor import UsageDataExtractor
from modules.utils.global_config import global_config

# 设置日志
logger = get_logger('tests.test_usage_recording')

def test_usage_extraction_from_dict():
    """测试从字典响应中提取用量数据"""
    print("\n测试从字典响应中提取用量数据:")
    print("=" * 50)
    
    # 模拟OpenAI格式的响应
    openai_response = {
        "id": "chatcmpl-123",
        "object": "chat.completion",
        "created": 1677652288,
        "model": "gpt-3.5-turbo",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "Hello! How can I help you today?"
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 9,
            "total_tokens": 19
        }
    }
    
    usage_data = UsageDataExtractor.extract_usage_data_from_dict(openai_response)
    print(f"提取的用量数据: {usage_data}")
    
    assert usage_data is not None, "应该能够提取用量数据"
    assert usage_data.get('prompt_tokens') == 10, "prompt_tokens应该为10"
    assert usage_data.get('completion_tokens') == 9, "completion_tokens应该为9"
    assert usage_data.get('total_tokens') == 19, "total_tokens应该为19"
    
    print("✓ 字典用量数据提取测试通过")

def test_usage_extraction_from_sse():
    """测试从SSE数据块中提取用量数据"""
    print("\n测试从SSE数据块中提取用量数据:")
    print("=" * 50)
    
    # 模拟SSE数据块
    sse_chunk_with_usage = b'data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1677652288,"model":"gpt-3.5-turbo","choices":[{"index":0,"delta":{"content":"Hello"},"finish_reason":null}],"usage":{"prompt_tokens":10,"completion_tokens":1,"total_tokens":11}}'
    
    usage_data = UsageDataExtractor.extract_usage_data_from_sse_chunk(sse_chunk_with_usage)
    print(f"提取的用量数据: {usage_data}")
    
    assert usage_data is not None, "应该能够提取用量数据"
    assert usage_data.get('prompt_tokens') == 10, "prompt_tokens应该为10"
    assert usage_data.get('completion_tokens') == 1, "completion_tokens应该为1"
    assert usage_data.get('total_tokens') == 11, "total_tokens应该为11"
    
    # 测试没有用量数据的SSE块
    sse_chunk_without_usage = b'data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1677652288,"model":"gpt-3.5-turbo","choices":[{"index":0,"delta":{"content":"Hello"},"finish_reason":null}]}'
    
    usage_data_empty = UsageDataExtractor.extract_usage_data_from_sse_chunk(sse_chunk_without_usage)
    print(f"无用量数据的SSE块: {usage_data_empty}")
    
    assert usage_data_empty is None, "没有用量数据时应该返回None"
    
    print("✓ SSE用量数据提取测试通过")

def test_global_config_status():
    """测试全局配置状态"""
    print("\n测试全局配置状态:")
    print("=" * 50)
    
    transformers_enabled = global_config.is_transformers_enabled()
    default_endpoint_style = global_config.get_default_endpoint_style()
    
    print(f"转换器启用状态: {transformers_enabled}")
    print(f"默认端点风格: {default_endpoint_style}")
    
    print("✓ 全局配置状态检查完成")

def test_sse_chunk_variations():
    """测试各种SSE数据块格式"""
    print("\n测试各种SSE数据块格式:")
    print("=" * 50)
    
    # 测试不同格式的SSE数据块
    test_cases = [
        # 标准格式
        b'data: {"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}}',
        # 带空格的格式
        b'data:   {"usage":{"prompt_tokens":20,"completion_tokens":10,"total_tokens":30}}',
        # 完整的OpenAI流式响应格式
        b'data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1677652288,"model":"gpt-3.5-turbo","choices":[{"index":0,"delta":{"content":"test"},"finish_reason":null}],"usage":{"prompt_tokens":15,"completion_tokens":3,"total_tokens":18}}',
        # [DONE] 标记
        b'data: [DONE]',
        # 无用量数据
        b'data: {"id":"chatcmpl-123","choices":[{"index":0,"delta":{"content":"test"}}]}',
        # 空数据
        b'data: ',
        # 非JSON数据
        b'data: invalid json',
    ]
    
    for i, chunk in enumerate(test_cases):
        print(f"\n测试用例 {i+1}: {chunk[:50]}...")
        try:
            usage_data = UsageDataExtractor.extract_usage_data_from_sse_chunk(chunk)
            print(f"  结果: {usage_data}")
        except Exception as e:
            print(f"  异常: {str(e)}")
    
    print("\n✓ SSE数据块格式变化测试完成")

def main():
    """运行所有测试"""
    print("开始用量记录功能测试")
    print("=" * 60)
    
    try:
        test_global_config_status()
        test_usage_extraction_from_dict()
        test_usage_extraction_from_sse()
        test_sse_chunk_variations()
        
        print("\n" + "=" * 60)
        print("✅ 所有用量记录测试通过!")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    main()