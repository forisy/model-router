#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重构验证测试脚本

验证重构后的代码是否正常工作
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.utils.endpoint_utils import EndpointUtils, ModeDetectionUtils
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('refactoring.test')

def test_endpoint_utils():
    """测试端点工具类"""
    logger.info("开始测试端点工具类...")
    
    # 测试strip_prefix
    test_cases = [
        ("/api/v1/chat/completions", ["/api/v1", "/api"], "chat/completions"),
        ("/v1/chat/completions", ["/v1", "/api"], "chat/completions"),
        ("/chat/completions", ["/api/v1", "/v1"], "chat/completions"),
        ("chat/completions", ["/api/v1", "/v1"], "chat/completions")
    ]
    
    for url, prefixes, expected in test_cases:
        result = EndpointUtils.strip_prefix(url, prefixes)
        logger.info(f"strip_prefix('{url}', {prefixes}) = '{result}' (期望: '{expected}')")
        assert result == expected, f"期望 {expected}, 但得到 {result}"
    
    # 测试detect_endpoint_style
    endpoint_styles = {
        "/v1/chat/completions": "openai",
        "/v1beta/models/{model}:generateContent": "gemini",
        "/v1beta/models/{model}:streamGenerateContent": "gemini"
    }
    
    style_test_cases = [
        ("/v1/chat/completions", "openai"),
        ("/v1beta/models/gemini-pro:generateContent", "gemini"),
        ("/v1beta/models/gemini-pro:streamGenerateContent", "gemini"),
        ("/unknown/endpoint", "openai")  # 默认值
    ]
    
    for endpoint, expected in style_test_cases:
        result = EndpointUtils.detect_endpoint_style(endpoint, endpoint_styles)
        logger.info(f"detect_endpoint_style('{endpoint}') = '{result}' (期望: '{expected}')")
        assert result == expected, f"期望 {expected}, 但得到 {result}"
    
    # 测试detect_streaming_request
    streaming_test_cases = [
        ("/v1/chat/completions", {"stream": True}, True),
        ("/v1/chat/completions", {"stream": False}, False),
        ("/v1/chat/completions", {"stream": "true"}, True),
        ("/v1/stream/chat/completions", {}, True),
        ("/v1/chat/completions", {}, False)
    ]
    
    for endpoint, request_data, expected in streaming_test_cases:
        result = EndpointUtils.detect_streaming_request(endpoint, request_data)
        logger.info(f"detect_streaming_request('{endpoint}', {request_data}) = {result} (期望: {expected})")
        assert result == expected, f"期望 {expected}, 但得到 {result}"
    
    # 测试normalize_endpoint_path
    normalize_test_cases = [
        ("chat/completions", "/chat/completions"),
        ("/chat/completions/", "/chat/completions"),
        ("/chat/completions", "/chat/completions"),
        ("/", "/")
    ]
    
    for endpoint, expected in normalize_test_cases:
        result = EndpointUtils.normalize_endpoint_path(endpoint)
        logger.info(f"normalize_endpoint_path('{endpoint}') = '{result}' (期望: '{expected}')")
        assert result == expected, f"期望 {expected}, 但得到 {result}"
    
    logger.info("端点工具类测试通过！")

def test_mode_detection_utils():
    """测试模式检测工具类"""
    logger.info("开始测试模式检测工具类...")
    
    # 测试基本功能（这里只是确保方法能正常调用）
    test_request = {"model": "gpt-3.5-turbo", "messages": []}
    
    try:
        result = ModeDetectionUtils.detect_mode_from_request(test_request)
        logger.info(f"detect_mode_from_request({test_request}) = '{result}'")
        assert result in ["standard", "thinking"], f"期望 'standard' 或 'thinking', 但得到 {result}"
        logger.info("模式检测工具类测试通过！")
    except ImportError as e:
        logger.warning(f"模式检测工具类测试跳过（缺少依赖）: {e}")
    except Exception as e:
        logger.error(f"模式检测工具类测试失败: {e}")
        raise

def main():
    """主测试函数"""
    logger.info("开始重构验证测试...")
    
    try:
        test_endpoint_utils()
        test_mode_detection_utils()
        
        logger.info("\n" + "="*50)
        logger.info("✅ 所有重构验证测试通过！")
        logger.info("="*50)
        
        return True
        
    except Exception as e:
        logger.error(f"\n" + "="*50)
        logger.error(f"❌ 重构验证测试失败: {e}")
        logger.error("="*50)
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)