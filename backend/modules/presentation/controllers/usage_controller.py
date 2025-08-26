"""使用统计控制器

处理API使用统计和计费相关的HTTP请求。
"""

from flask import Blueprint, request, jsonify
from typing import Dict, Any, Optional

from modules.presentation.base_controller import BaseController
from modules.core.container import get_service
from modules.core.service_factory import service_factory
from modules.middleware.auth_middleware import require_auth, require_admin
from modules.utils.global_logger import get_logger


class UsageController(BaseController):
    """使用统计控制器
    
    处理API使用统计、计费和报告生成。
    """
    
    def __init__(self):
        super().__init__()
        self.usage_service = get_service('usage_application_service')
        self.pricing_service = service_factory.get_pricing_service()
        self.logger = get_logger('presentation.usage_controller')
    
    def register_routes(self, blueprint: Blueprint):
        """注册使用统计相关路由"""
        
        # 管理员用量记录路由（兼容旧API）
        blueprint.add_url_rule(
            '/api/admin/usage',
            'get_usage_records',
            self.get_usage_records,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/admin/usage/summary',
            'get_admin_usage_summary',
            self.get_admin_usage_summary,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/admin/usage',
            'delete_old_records',
            self.delete_old_records,
            methods=['DELETE']
        )
        
        # 使用统计查询
        blueprint.add_url_rule(
            '/usage/summary',
            'get_usage_summary',
            self.get_usage_summary,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/usage/details',
            'get_usage_details',
            self.get_usage_details,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/usage/user/<user_id>',
            'get_user_usage',
            self.get_user_usage,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/usage/api-key/<api_key_id>',
            'get_api_key_usage',
            self.get_api_key_usage,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/usage/model/<model_name>',
            'get_model_usage',
            self.get_model_usage,
            methods=['GET']
        )
        
        # 计费相关
        blueprint.add_url_rule(
            '/billing/summary',
            'get_billing_summary',
            self.get_billing_summary,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/billing/user/<user_id>',
            'get_user_billing',
            self.get_user_billing,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/billing/invoice',
            'generate_invoice',
            self.generate_invoice,
            methods=['POST']
        )
        
        # 价格管理
        blueprint.add_url_rule(
            '/pricing/models',
            'get_model_pricing',
            self.get_model_pricing,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/pricing/models',
            'update_model_pricing',
            self.update_model_pricing,
            methods=['PUT']
        )
        
        blueprint.add_url_rule(
            '/pricing/calculate',
            'calculate_cost',
            self.calculate_cost,
            methods=['POST']
        )
        
        # 报告生成
        blueprint.add_url_rule(
            '/reports/usage',
            'generate_usage_report',
            self.generate_usage_report,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/reports/billing',
            'generate_billing_report',
            self.generate_billing_report,
            methods=['POST']
        )
        
        # 配额管理
        blueprint.add_url_rule(
            '/quota/user/<user_id>',
            'get_user_quota',
            self.get_user_quota,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/quota/user/<user_id>',
            'update_user_quota',
            self.update_user_quota,
            methods=['PUT']
        )
        
        self.logger.info("使用统计控制器路由注册完成")
    
    @require_auth
    def get_usage_summary(self):
        """获取使用统计摘要"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            user_id = request.args.get('user_id')
            model_name = request.args.get('model')
            provider_id = request.args.get('provider_id')  # 添加provider_id参数
            
            # 构建筛选条件
            filters = {}
            if start_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in start_date or 'Z' in start_date:
                    # ISO格式日期
                    filters['start_date'] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天开始时间
                    filters['start_date'] = datetime.strptime(start_date, '%Y-%m-%d')
            if end_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in end_date or 'Z' in end_date:
                    # ISO格式日期
                    filters['end_date'] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天结束时间（23:59:59）
                    from datetime import timedelta
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    filters['end_date'] = end_datetime + timedelta(days=1) - timedelta(seconds=1)
            if user_id:
                filters['user_id'] = user_id
            if model_name:
                # 如果模型名称以virtual/开头，使用virtual_model_name字段筛选
                if model_name.startswith('virtual/'):
                    # 使用完整的虚拟模型名称进行筛选
                    filters['virtual_model_name'] = model_name
                else:
                    filters['model_name'] = model_name
            if provider_id:
                filters['provider_id'] = provider_id  # 添加provider_id到筛选条件
            
            summary = self.usage_service.get_usage_statistics(**filters)
            
            return self.success_response(summary)
            
        except Exception as e:
            self.logger.error(f"获取使用统计摘要失败: {str(e)}")
            return self.error_response("获取使用统计摘要失败", 500)
    
    @require_auth
    def get_usage_details(self):
        """获取详细使用记录"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            user_id = request.args.get('user_id')
            model_name = request.args.get('model')
            provider_id = request.args.get('provider_id')
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            
            # 构建筛选条件
            filters = {}
            if start_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in start_date or 'Z' in start_date:
                    # ISO格式日期
                    filters['start_date'] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天开始时间
                    filters['start_date'] = datetime.strptime(start_date, '%Y-%m-%d')
            if end_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in end_date or 'Z' in end_date:
                    # ISO格式日期
                    filters['end_date'] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天结束时间（23:59:59）
                    from datetime import timedelta
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    filters['end_date'] = end_datetime + timedelta(days=1) - timedelta(seconds=1)
            if user_id:
                filters['user_id'] = user_id
            if model_name:
                # 如果模型名称以virtual/开头，使用virtual_model_name字段筛选
                if model_name.startswith('virtual/'):
                    # 使用完整的虚拟模型名称进行筛选
                    filters['virtual_model_name'] = model_name
                else:
                    filters['model_name'] = model_name
            if provider_id:
                filters['provider_id'] = provider_id
            
            # 计算偏移量
            offset = (page - 1) * per_page
            
            records = self.usage_service.get_usage_records(
                filters=filters,
                limit=per_page,
                offset=offset
            )
            
            # 获取总数（用于分页）
            total_count = self.usage_service.count_usage_records(
                filters=filters
            )
            
            # 返回统一的分页格式
            return jsonify({
                'data': records,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total_count,
                    'pages': (total_count + per_page - 1) // per_page
                }
            })
            
        except Exception as e:
            self.logger.error(f"获取使用详情失败: {str(e)}")
            return self.error_response("获取使用详情失败", 500)
    
    @require_auth
    def get_user_usage(self, user_id: str):
        """获取用户使用统计"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            model_name = request.args.get('model')
            
            # 构建筛选条件
            filters = {'user_id': user_id}
            if start_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in start_date or 'Z' in start_date:
                    # ISO格式日期
                    filters['start_date'] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天开始时间
                    filters['start_date'] = datetime.strptime(start_date, '%Y-%m-%d')
            if end_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in end_date or 'Z' in end_date:
                    # ISO格式日期
                    filters['end_date'] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天结束时间（23:59:59）
                    from datetime import timedelta
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    filters['end_date'] = end_datetime + timedelta(days=1) - timedelta(seconds=1)
            if model_name:
                filters['model_name'] = model_name
            
            usage = self.usage_service.get_usage_statistics(filters)
            
            return self.success_response(usage)
            
        except Exception as e:
            self.logger.error(f"获取用户使用统计失败: {str(e)}")
            return self.error_response("获取用户使用统计失败", 500)
    
    @require_auth
    def get_api_key_usage(self, api_key_id: str):
        """获取API密钥使用统计"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            model_name = request.args.get('model')
            
            # 构建筛选条件
            filters = {'api_key_id': api_key_id}
            if start_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in start_date or 'Z' in start_date:
                    # ISO格式日期
                    filters['start_date'] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天开始时间
                    filters['start_date'] = datetime.strptime(start_date, '%Y-%m-%d')
            if end_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in end_date or 'Z' in end_date:
                    # ISO格式日期
                    filters['end_date'] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天结束时间（23:59:59）
                    from datetime import timedelta
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    filters['end_date'] = end_datetime + timedelta(days=1) - timedelta(seconds=1)
            if model_name:
                filters['model_name'] = model_name
            
            usage = self.usage_service.get_usage_statistics(filters)
            
            return self.success_response(usage)
            
        except Exception as e:
            self.logger.error(f"获取API密钥使用统计失败: {str(e)}")
            return self.error_response("获取API密钥使用统计失败", 500)
    
    @require_auth
    def get_model_usage(self, model_name: str):
        """获取模型使用统计"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            user_id = request.args.get('user_id')
            
            # 构建筛选条件
            filters = {}
            # 如果模型名称以virtual/开头，使用virtual_model_name字段筛选
            if model_name.startswith('virtual/'):
                # 使用完整的虚拟模型名称进行筛选
                filters['virtual_model_name'] = model_name
            else:
                filters['model_name'] = model_name
            if start_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in start_date or 'Z' in start_date:
                    # ISO格式日期
                    filters['start_date'] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天开始时间
                    filters['start_date'] = datetime.strptime(start_date, '%Y-%m-%d')
            if end_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in end_date or 'Z' in end_date:
                    # ISO格式日期
                    filters['end_date'] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天结束时间（23:59:59）
                    from datetime import timedelta
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    filters['end_date'] = end_datetime + timedelta(days=1) - timedelta(seconds=1)
            if user_id:
                filters['user_id'] = user_id
            
            usage = self.usage_service.get_usage_statistics(filters)
            
            return self.success_response(usage)
            
        except Exception as e:
            self.logger.error(f"获取模型使用统计失败: {str(e)}")
            return self.error_response("获取模型使用统计失败", 500)
    
    @require_auth
    def get_billing_summary(self):
        """获取计费摘要"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            user_id = request.args.get('user_id')
            
            summary = self.pricing_service.get_billing_summary(
                start_date=start_date,
                end_date=end_date,
                user_id=user_id
            )
            
            return self.success_response(summary)
            
        except Exception as e:
            self.logger.error(f"获取计费摘要失败: {str(e)}")
            return self.error_response("获取计费摘要失败", 500)
    
    @require_auth
    def get_user_billing(self, user_id: str):
        """获取用户计费信息"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            
            billing = self.pricing_service.get_user_billing(
                user_id=user_id,
                start_date=start_date,
                end_date=end_date
            )
            
            return self.success_response(billing)
            
        except Exception as e:
            self.logger.error(f"获取用户计费信息失败: {str(e)}")
            return self.error_response("获取用户计费信息失败", 500)
    
    @require_auth
    @require_admin
    def generate_invoice(self):
        """生成发票"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 验证必需字段
            required_fields = ['user_id', 'start_date', 'end_date']
            validation_result = self.validate_required_fields(data, required_fields)
            if not validation_result['valid']:
                return self.error_response(validation_result['message'], 400)
            
            invoice = self.pricing_service.generate_invoice(
                user_id=data['user_id'],
                start_date=data['start_date'],
                end_date=data['end_date'],
                invoice_type=data.get('invoice_type', 'standard')
            )
            
            return self.success_response(
                invoice,
                "发票生成成功",
                201
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"生成发票失败: {str(e)}")
            return self.error_response("生成发票失败", 500)
    
    @require_auth
    def get_model_pricing(self):
        """获取模型价格信息"""
        try:
            pricing = self.pricing_service.get_model_pricing()
            return self.success_response(pricing)
            
        except Exception as e:
            self.logger.error(f"获取模型价格失败: {str(e)}")
            return self.error_response("获取模型价格失败", 500)
    
    @require_auth
    @require_admin
    def update_model_pricing(self):
        """更新模型价格"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            updated_pricing = self.pricing_service.update_model_pricing(data)
            
            return self.success_response(
                updated_pricing,
                "模型价格更新成功"
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"更新模型价格失败: {str(e)}")
            return self.error_response("更新模型价格失败", 500)
    
    @require_auth
    def calculate_cost(self):
        """计算使用成本"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 验证必需字段
            required_fields = ['model_name', 'input_tokens', 'output_tokens']
            validation_result = self.validate_required_fields(data, required_fields)
            if not validation_result['valid']:
                return self.error_response(validation_result['message'], 400)
            
            cost = self.pricing_service.calculate_cost(
                model_name=data['model_name'],
                input_tokens=data['input_tokens'],
                output_tokens=data['output_tokens'],
                request_type=data.get('request_type', 'chat')
            )
            
            return self.success_response(cost)
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"计算成本失败: {str(e)}")
            return self.error_response("计算成本失败", 500)
    
    @require_auth
    @require_admin
    def generate_usage_report(self):
        """生成使用报告"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 验证必需字段
            required_fields = ['start_date', 'end_date', 'report_type']
            validation_result = self.validate_required_fields(data, required_fields)
            if not validation_result['valid']:
                return self.error_response(validation_result['message'], 400)
            
            report = self.usage_service.generate_usage_report(
                start_date=data['start_date'],
                end_date=data['end_date'],
                report_type=data['report_type'],
                filters=data.get('filters', {})
            )
            
            return self.success_response(
                report,
                "使用报告生成成功",
                201
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"生成使用报告失败: {str(e)}")
            return self.error_response("生成使用报告失败", 500)
    
    @require_auth
    @require_admin
    def generate_billing_report(self):
        """生成计费报告"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 验证必需字段
            required_fields = ['start_date', 'end_date', 'report_type']
            validation_result = self.validate_required_fields(data, required_fields)
            if not validation_result['valid']:
                return self.error_response(validation_result['message'], 400)
            
            report = self.pricing_service.generate_billing_report(
                start_date=data['start_date'],
                end_date=data['end_date'],
                report_type=data['report_type'],
                filters=data.get('filters', {})
            )
            
            return self.success_response(
                report,
                "计费报告生成成功",
                201
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"生成计费报告失败: {str(e)}")
            return self.error_response("生成计费报告失败", 500)
    
    @require_auth
    def get_user_quota(self, user_id: str):
        """获取用户配额信息"""
        try:
            quota = self.usage_service.get_user_quota(user_id)
            if not quota:
                return self.error_response("用户不存在", 404)
            
            return self.success_response(quota)
            
        except Exception as e:
            self.logger.error(f"获取用户配额失败: {str(e)}")
            return self.error_response("获取用户配额失败", 500)
    
    @require_auth
    @require_admin
    def update_user_quota(self, user_id: str):
        """更新用户配额"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            updated_quota = self.usage_service.update_user_quota(
                user_id=user_id,
                **data
            )
            
            if not updated_quota:
                return self.error_response("用户不存在", 404)
            
            return self.success_response(
                updated_quota,
                "用户配额更新成功"
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"更新用户配额失败: {str(e)}")
            return self.error_response("更新用户配额失败", 500)
    
    @require_auth
    def get_usage_records(self):
        """获取用量记录列表（兼容旧API）"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            model_name = request.args.get('model_name')
            provider_id = request.args.get('provider_id')
            
            # 支持新的分页参数
            page = int(request.args.get('page', 1))
            per_page = int(request.args.get('per_page', request.args.get('limit', 100)))
            
            # 计算offset（兼容旧的limit/offset参数）
            if 'offset' in request.args:
                offset = int(request.args.get('offset', 0))
            else:
                offset = (page - 1) * per_page
            
            limit = per_page
            
            # 构建筛选条件
            filters = {}
            if start_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in start_date or 'Z' in start_date:
                    # ISO格式日期
                    filters['start_date'] = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天开始时间
                    filters['start_date'] = datetime.strptime(start_date, '%Y-%m-%d')
            if end_date:
                from datetime import datetime
                # 处理YYYY-MM-DD格式的日期字符串
                if 'T' in end_date or 'Z' in end_date:
                    # ISO格式日期
                    filters['end_date'] = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                else:
                    # YYYY-MM-DD格式日期，设置为当天结束时间（23:59:59）
                    from datetime import timedelta
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    filters['end_date'] = end_datetime + timedelta(days=1) - timedelta(seconds=1)
            if model_name:
                # 如果模型名称以virtual/开头，使用virtual_model_name字段筛选
                if model_name.startswith('virtual/'):
                    # 使用完整的虚拟模型名称进行筛选
                    filters['virtual_model_name'] = model_name
                else:
                    filters['model_name'] = model_name
            if provider_id:
                filters['provider_id'] = provider_id
            
            # 获取用量记录
            records = self.usage_service.get_usage_records(
                filters=filters,
                limit=limit,
                offset=offset
            )
            
            # 获取总记录数（用于分页）
            total = self.usage_service.count_usage_records(
                filters=filters
            )
            
            # 转换为字典格式，确保字段名与前端期望一致
            records_data = [{
                'id': record['id'],
                'user_id': record.get('user_id'),
                'api_key_id': record.get('api_key_id'),  # 可能不存在
                'model_name': record['model_name'],
                'virtual_model_name': record.get('virtual_model_name', ''),
                'provider_id': record.get('provider_id', ''),  # usage_service已经返回字符串格式
                'prompt_tokens': record.get('prompt_tokens', 0),  # 使用正确的字段名
                'completion_tokens': record.get('completion_tokens', 0),  # 使用正确的字段名
                'cached_tokens': record.get('cached_tokens', 0),  # 使用正确的字段名
                'audio_tokens': record.get('audio_tokens', 0),  # 使用正确的字段名
                'reasoning_tokens': record.get('reasoning_tokens', 0),  # 使用正确的字段名
                'total_tokens': record.get('total_tokens', 0),
                'cost': float(record.get('cost', 0.0)),  # 使用正确的字段名
                'request_id': record.get('request_id', ''),
                'mode': record.get('mode', 'standard'),
                'timestamp': record.get('timestamp', '')  # 使用正确的字段名
            } for record in records]
            
            # 计算总页数
            total_pages = (total + per_page - 1) // per_page
            
            return jsonify({
                "data": records_data,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "pages": total_pages
                }
            })
        except Exception as e:
            self.logger.error(f"获取用量记录失败: {str(e)}")
            return jsonify({"error": "获取用量记录失败"}), 500
    
    @require_auth
    def get_admin_usage_summary(self):
        """获取用量统计摘要（兼容旧API）"""
        try:
            # 获取查询参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            model_name = request.args.get('model_name')
            provider_id = request.args.get('provider_id')
            
            # 获取用量统计摘要
            summary = self.usage_service.get_usage_summary(
                start_date=start_date,
                end_date=end_date,
                model_name=model_name,
                provider_id=provider_id
            )
            
            return jsonify(summary)
        except Exception as e:
            self.logger.error(f"获取用量统计摘要失败: {str(e)}")
            return jsonify({"error": "获取用量统计摘要失败"}), 500
    
    @require_auth
    def delete_old_records(self):
        """删除旧的用量记录（兼容旧API）"""
        try:
            # 检查是否有days参数，如果有则删除指定天数之前的记录
            days = request.args.get('days')
            if days is not None:
                days = int(days)
                deleted_count = self.usage_service.delete_old_records(days)
                return jsonify({
                    "message": f"成功删除 {deleted_count} 条记录",
                    "deleted_count": deleted_count
                })
            else:
                # 如果没有days参数，则清空所有记录
                deleted_count = self.usage_service.clear_all_records()
                return jsonify({
                    "message": f"成功清空所有用量记录，共 {deleted_count} 条",
                    "deleted_count": deleted_count
                })
        except Exception as e:
            self.logger.error(f"删除用量记录失败: {str(e)}")
            return jsonify({"error": "删除用量记录失败"}), 500