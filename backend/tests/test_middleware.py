#!/usr/bin/env python3
"""中间件系统测试脚本

用于验证中间件系统是否正常工作。
"""

import sys
import os
import logging
from flask import Flask, request

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.middleware import (
    get_middleware_manager,
    get_middleware_registry,
    register_conversation_middlewares,
    MiddlewareContext
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def test_middleware_system():
    """测试中间件系统"""
    logger = logging.getLogger("middleware.test")
    
    try:
        # 创建Flask应用
        app = Flask(__name__)
        
        with app.app_context():
            with app.test_request_context('/api/v1/chat/completions', method='POST', json={'model': 'gpt-3.5-turbo'}):
                logger.info("开始测试中间件系统...")
                
                # 1. 测试中间件注册
                logger.info("1. 测试中间件注册...")
                register_conversation_middlewares()
                registry = get_middleware_registry()
                manager = get_middleware_manager()
                
                available_classes = registry.list_available_middleware_classes()
                logger.info(f"可用中间件类: {available_classes}")
                
                # 2. 测试中间件链
                logger.info("2. 测试中间件链...")
                chain_config = registry.get_chain_config("conversation_chain")
                logger.info(f"对话链配置: {len(chain_config.get('middlewares', []))} 个中间件")
                
                # 3. 测试中间件执行
                logger.info("3. 测试中间件执行...")
                
                def test_handler(context: MiddlewareContext):
                    """测试处理器"""
                    logger.info("核心处理器被调用")
                    return {"status": "success", "message": "测试成功"}
                
                context = MiddlewareContext(
                    request=request,
                    data={
                        'model_name': 'gpt-3.5-turbo',
                        'endpoint': '/chat/completions',
                        'api_prefix': '/api/v1'
                    }
                )
                
                result = manager.execute_with_middleware(
                    request=request,
                    handler=test_handler,
                    chain_name="conversation_chain"
                )
                
                logger.info(f"中间件执行结果: {result}")
                
                # 4. 测试中间件状态
                logger.info("4. 测试中间件状态...")
                chain = manager.get_chain("conversation_chain")
                middleware_count = len(chain.list_middlewares())
                logger.info(f"对话链包含 {middleware_count} 个中间件")
                
                logger.info("中间件系统测试完成！")
                return True
                
    except Exception as e:
        logger.error(f"中间件系统测试失败: {str(e)}", exc_info=True)
        return False

def test_individual_middlewares():
    """测试单个中间件"""
    logger = logging.getLogger("middleware.individual_test")
    
    try:
        from modules.middleware.request_middlewares import RequestValidationMiddleware
        from modules.middleware.response_middlewares import ResponseFormattingMiddleware
        
        app = Flask(__name__)
        
        with app.app_context():
            with app.test_request_context('/api/v1/chat/completions', method='POST', json={'model': 'gpt-3.5-turbo'}):
                logger.info("开始测试单个中间件...")
                
                # 测试请求验证中间件
                logger.info("测试请求验证中间件...")
                validation_middleware = RequestValidationMiddleware(required_fields=['model'])
                
                context = MiddlewareContext(
                    request=request,
                    data={}
                )
                
                validation_middleware.process_request(context)
                logger.info(f"验证结果: {context.data}")
                
                # 测试响应格式化中间件
                logger.info("测试响应格式化中间件...")
                formatting_middleware = ResponseFormattingMiddleware()
                
                context.response = {"test": "data"}
                formatting_middleware.process_response(context)
                logger.info(f"格式化结果: {context.response}")
                
                logger.info("单个中间件测试完成！")
                return True
                
    except Exception as e:
        logger.error(f"单个中间件测试失败: {str(e)}", exc_info=True)
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("中间件系统测试")
    print("=" * 50)
    
    # 测试中间件系统
    system_test_result = test_middleware_system()
    print(f"\n中间件系统测试: {'通过' if system_test_result else '失败'}")
    
    # 测试单个中间件
    individual_test_result = test_individual_middlewares()
    print(f"单个中间件测试: {'通过' if individual_test_result else '失败'}")
    
    # 总结
    print("\n=" * 10)
    if system_test_result and individual_test_result:
        print("✅ 所有测试通过！中间件系统工作正常。")
    else:
        print("❌ 部分测试失败，请检查错误日志。")
    print("=" * 50)