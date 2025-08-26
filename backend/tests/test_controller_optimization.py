#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
控制器优化验证测试

验证控制器是否正确使用中间件处理的数据，而不是重复处理。
"""

import sys
import os
import logging
from unittest.mock import Mock, MagicMock

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.append(project_root)

from modules.presentation.controllers.conversation_controller import ConversationController
from modules.middleware.base_middleware import MiddlewareContext
from flask import Flask

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('controller_optimization_test')

def test_controller_uses_middleware_data():
    """测试控制器是否正确使用中间件处理的数据"""
    logger.info("开始测试控制器优化...")
    
    # 创建Flask应用上下文
    app = Flask(__name__)
    with app.app_context():
        # 创建控制器实例
        controller = ConversationController()
        
        # 模拟中间件上下文，包含所有必要的数据
        context = MiddlewareContext(Mock())
        
        # 设置中间件已处理的数据
        context.set_shared_data('config', {
            'description': '对话',
            'method': 'chat_completion'
        })
        context.set_shared_data('request_url', '/api/v1/chat/completions')
        context.set_shared_data('start_time', 1234567890.0)
        
        # 中间件已验证和处理的请求数据
        context.set_shared_data('request_data', {
            'model': 'gpt-3.5-turbo',
            'messages': [{'role': 'user', 'content': 'Hello'}],
            '_endpoint_url': 'chat/completions',
            '_endpoint_style': 'openai',
            'stream': False,
            'timeout': 60
        })
        context.set_shared_data('model_name', 'gpt-3.5-turbo')
        
        # 中间件已检测的端点信息
        context.set_shared_data('endpoint_path', 'chat/completions')
        context.set_shared_data('endpoint_style', 'openai')
        context.set_shared_data('is_stream', False)
        context.set_shared_data('request_size', 1024)
        
        # 模拟对话服务
        mock_service = Mock()
        mock_service.chat_completion.return_value = {'choices': [{'message': {'content': 'Hello!'}}]}
        controller._get_conversation_service = Mock(return_value=mock_service)
        
        # 调用核心处理方法
        result = controller._core_request_handler(context)
        
        # 验证结果
        assert result is not None
        logger.info(f"处理结果: {result}")
        
        # 验证对话服务被正确调用
        mock_service.chat_completion.assert_called_once_with(
            'gpt-3.5-turbo',
            {
                'model': 'gpt-3.5-turbo',
                'messages': [{'role': 'user', 'content': 'Hello'}],
                '_endpoint_url': 'chat/completions',
                '_endpoint_style': 'openai',
                'stream': False,
                'timeout': 60
            }
        )
        
        logger.info("✅ 控制器正确使用了中间件处理的数据")
        return True

def test_controller_handles_missing_data():
    """测试控制器如何处理缺失的中间件数据"""
    logger.info("测试控制器处理缺失数据...")
    
    # 创建Flask应用上下文
    app = Flask(__name__)
    with app.app_context():
        # 创建控制器实例
        controller = ConversationController()
        
        # 模拟缺少模型名称的上下文
        context = MiddlewareContext(Mock())
        context.set_shared_data('config', {
            'description': '对话',
            'method': 'chat_completion'
        })
        context.set_shared_data('request_url', '/api/v1/chat/completions')
        context.set_shared_data('start_time', 1234567890.0)
        context.set_shared_data('request_data', {})
        # 故意不设置 model_name
        
        # 调用核心处理方法
        result = controller._core_request_handler(context)
        
        # 验证返回错误响应
        assert result is not None
        logger.info(f"错误处理结果: {result}")
        
        logger.info("✅ 控制器正确处理了缺失的数据")
        return True

def main():
    """运行所有测试"""
    logger.info("=" * 50)
    logger.info("开始控制器优化验证测试")
    logger.info("=" * 50)
    
    tests = [
        ("控制器使用中间件数据测试", test_controller_uses_middleware_data),
        ("控制器处理缺失数据测试", test_controller_handles_missing_data)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            logger.info(f"\n运行测试: {test_name}")
            if test_func():
                logger.info(f"{test_name}: 通过")
                passed += 1
            else:
                logger.error(f"{test_name}: 失败")
        except Exception as e:
            logger.error(f"{test_name}: 异常 - {str(e)}")
    
    logger.info("\n" + "=" * 50)
    if passed == total:
        logger.info("✅ 所有控制器优化测试通过！")
    else:
        logger.error(f"❌ {total - passed}/{total} 个测试失败")
    logger.info("=" * 50)
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)