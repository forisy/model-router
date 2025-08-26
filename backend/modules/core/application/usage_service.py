"""用量统计应用服务实现

重构为符合洋葱架构的应用服务，实现UsageApplicationService接口
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
from abc import ABC, abstractmethod

# 本地定义接口以避免循环导入
class UsageApplicationServiceInterface(ABC):
    """使用统计应用服务接口"""
    
    @abstractmethod
    def record_usage(self, model_name: str, provider_id: str,
                    prompt_tokens: int = 0, completion_tokens: int = 0,
                    total_tokens: int = 0, cost: float = 0.0,
                    user_id: Optional[str] = None,
                    virtual_model_name: Optional[str] = None,
                    cached_tokens: int = 0, audio_tokens: int = 0,
                    reasoning_tokens: int = 0, request_id: Optional[str] = None,
                    mode: str = "standard") -> Dict[str, Any]:
        """记录使用情况"""
        pass
    
    @abstractmethod
    def get_usage_statistics(self, start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None,
                           model_name: Optional[str] = None,
                           provider_id: Optional[str] = None,
                           user_id: Optional[str] = None) -> Dict[str, Any]:
        """获取使用统计"""
        pass
    
    @abstractmethod
    def get_usage_records(self, limit: int = 100, offset: int = 0,
                         model_name: Optional[str] = None,
                         provider_id: Optional[str] = None,
                         user_id: Optional[str] = None,
                         filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """获取使用记录"""
        pass
from modules.core.onion.interfaces import UsageRecordRepository
from modules.core.onion.domain import UsageRecordEntity, UsageRecordId, ProviderId, UserId, UsageMode
from modules.core.service_factory import service_factory

from modules.utils.global_logger import get_logger

logger = get_logger('core.usage_service')


class UsageApplicationService(UsageApplicationServiceInterface):
    """用量统计应用服务 - 符合洋葱架构的实现"""
    
    def __init__(self, usage_repository: UsageRecordRepository):
        """初始化用量统计服务，注入必要的依赖"""
        self.usage_repository = usage_repository
        logger.info("用量统计应用服务初始化完成")
    
    def record_usage(self, model_name: str, provider_id: str,
                    prompt_tokens: int = 0, completion_tokens: int = 0,
                    total_tokens: int = 0, cost: float = 0.0,
                    user_id: Optional[str] = None,
                    virtual_model_name: Optional[str] = None,
                    cached_tokens: int = 0, audio_tokens: int = 0,
                    reasoning_tokens: int = 0, request_id: Optional[str] = None,
                    mode: str = "standard") -> Dict[str, Any]:
        """记录使用情况"""
        try:
            # 验证必要参数
            if not model_name or not provider_id:
                logger.warning(f"记录用量数据缺少必要参数: model_name={model_name}, provider_id={provider_id}")
                return {"success": False, "error": "缺少必要参数"}
            
            # 如果没有提供cost，尝试计算成本
            if cost == 0.0:
                try:
                    pricing_service = service_factory.get_pricing_service()
                    # 构造token_usage字典
                    token_usage = {
                        "prompt": prompt_tokens,
                        "completion": completion_tokens
                    }
                    # 如果有缓存token或其他类型的token，也添加到字典中
                    if cached_tokens > 0:
                        token_usage["cached"] = cached_tokens
                    if audio_tokens > 0:
                        token_usage["audio"] = audio_tokens
                    if reasoning_tokens > 0:
                        token_usage["reasoning"] = reasoning_tokens
                    
                    cost = pricing_service.calculate_cost(
                        provider_id=provider_id,
                        model_name=model_name,
                        token_usage=token_usage,
                        mode=mode
                    )
                except Exception as e:
                    logger.warning(f"计算成本失败: {str(e)}")
                    cost = 0.0
            
            # 转换模式
            usage_mode = UsageMode.STANDARD
            if mode == "thinking":
                usage_mode = UsageMode.THINKING
            elif mode == "fast":
                usage_mode = UsageMode.FAST
            
            # 创建用量记录实体
            usage_record = UsageRecordEntity(
                model_name=model_name,
                virtual_model_name=virtual_model_name,
                provider_id=ProviderId(provider_id),
                user_id=UserId(user_id) if user_id else None,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cached_tokens=cached_tokens,
                audio_tokens=audio_tokens,
                reasoning_tokens=reasoning_tokens,
                cost=cost,
                request_id=request_id,
                mode=usage_mode,
                timestamp=datetime.now(timezone.utc).replace(tzinfo=None)
            )
            
            # 保存记录
            saved_record = self.usage_repository.save(usage_record)
            
            logger.info(f"记录用量数据: 模型={model_name}, 虚拟模型={virtual_model_name}, 提供商={provider_id}, "
                       f"提示词={prompt_tokens}(含缓存={cached_tokens}, 音频={audio_tokens}), 完成={completion_tokens}, "
                       f"推理={reasoning_tokens}, 总计={total_tokens}, 成本=${cost}, 模式={mode}")
            
            return {
                "success": True,
                "record_id": saved_record.id,
                "cost": cost
            }
            
        except Exception as e:
            logger.error(f"记录用量数据失败: {str(e)}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    def get_usage_statistics(self, start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None,
                           model_name: Optional[str] = None,
                           provider_id: Optional[str] = None,
                           user_id: Optional[str] = None) -> Dict[str, Any]:
        """获取使用统计"""
        try:
            # 获取使用记录
            records = self._fetch_usage_records(
                start_date, end_date, model_name, provider_id, user_id
            )
            
            # 计算统计信息
            statistics = self._calculate_usage_statistics(records)
            
            # 兼容前端期望的API格式
            return self._format_statistics_response(statistics, start_date, end_date)
            
        except Exception as e:
            logger.error(f"获取使用统计失败: {str(e)}", exc_info=True)
            return {"error": str(e)}

    def _fetch_usage_records(self, start_date: Optional[datetime], end_date: Optional[datetime],
                           model_name: Optional[str], provider_id: Optional[str], 
                           user_id: Optional[str]) -> List:
        """获取使用记录"""
        # 转换参数为正确的类型
        provider_id_obj = ProviderId(provider_id) if provider_id else None
        user_id_obj = UserId(user_id) if user_id else None
        
        # 处理虚拟模型筛选
        virtual_model_name = None
        actual_model_name = model_name
        if model_name and model_name.startswith('virtual/'):
            virtual_model_name = model_name
            actual_model_name = None
        
        # 获取使用记录
        return self.usage_repository.find_by_criteria(
            start_date=start_date,
            end_date=end_date,
            model_name=actual_model_name,
            virtual_model_name=virtual_model_name,
            provider_id=provider_id_obj,
            user_id=user_id_obj
        )

    def _calculate_usage_statistics(self, records: List) -> Dict[str, Any]:
        """计算使用统计信息"""
        # 计算基本统计信息
        total_requests = len(records)
        total_tokens = sum(record.total_tokens for record in records)
        total_prompt_tokens = sum(record.prompt_tokens for record in records)
        total_completion_tokens = sum(record.completion_tokens for record in records)
        total_cached_tokens = sum(record.cached_tokens for record in records)
        total_audio_tokens = sum(record.audio_tokens for record in records)
        total_reasoning_tokens = sum(record.reasoning_tokens for record in records)
        total_cost = sum(record.cost for record in records)
        
        # 计算平均值
        avg_prompt_tokens = total_prompt_tokens / total_requests if total_requests > 0 else 0
        avg_completion_tokens = total_completion_tokens / total_requests if total_requests > 0 else 0
        avg_cached_tokens = total_cached_tokens / total_requests if total_requests > 0 else 0
        avg_audio_tokens = total_audio_tokens / total_requests if total_requests > 0 else 0
        avg_reasoning_tokens = total_reasoning_tokens / total_requests if total_requests > 0 else 0
        avg_total_tokens = total_tokens / total_requests if total_requests > 0 else 0
        avg_cost = total_cost / total_requests if total_requests > 0 else 0
        
        # 按模型分组统计
        model_stats = self._calculate_model_statistics(records)
        
        # 按提供商分组统计
        provider_stats = self._calculate_provider_statistics(records)
        
        return {
            "summary": {
                "total_requests": total_requests,
                "total_prompt_tokens": total_prompt_tokens,
                "total_completion_tokens": total_completion_tokens,
                "total_cached_tokens": total_cached_tokens,
                "total_audio_tokens": total_audio_tokens,
                "total_reasoning_tokens": total_reasoning_tokens,
                "total_tokens": total_tokens,
                "total_cost": round(total_cost, 4),
                "avg_prompt_tokens": round(avg_prompt_tokens, 2),
                "avg_completion_tokens": round(avg_completion_tokens, 2),
                "avg_cached_tokens": round(avg_cached_tokens, 2),
                "avg_audio_tokens": round(avg_audio_tokens, 2),
                "avg_reasoning_tokens": round(avg_reasoning_tokens, 2),
                "avg_total_tokens": round(avg_total_tokens, 2),
                "avg_cost": round(avg_cost, 4)
            },
            "model_stats": model_stats,
            "provider_stats": provider_stats,
            "total_requests": total_requests,
            "total_tokens": total_tokens,
            "total_prompt_tokens": total_prompt_tokens,
            "total_completion_tokens": total_completion_tokens,
            "total_cost": round(total_cost, 4),
            "model_statistics": model_stats
        }

    def _calculate_model_statistics(self, records: List) -> Dict[str, Any]:
        """计算模型统计数据"""
        model_stats = {}
        for record in records:
            # 优先使用虚拟模型名称，如果没有则使用实际模型名称
            model_key = record.virtual_model_name or record.model_name
            if model_key not in model_stats:
                model_stats[model_key] = {
                    "requests": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "cached_tokens": 0,
                    "audio_tokens": 0,
                    "reasoning_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0
                }
            
            model_stats[model_key]["requests"] += 1
            model_stats[model_key]["prompt_tokens"] += record.prompt_tokens
            model_stats[model_key]["completion_tokens"] += record.completion_tokens
            model_stats[model_key]["cached_tokens"] += record.cached_tokens
            model_stats[model_key]["audio_tokens"] += record.audio_tokens
            model_stats[model_key]["reasoning_tokens"] += record.reasoning_tokens
            model_stats[model_key]["total_tokens"] += record.total_tokens
            model_stats[model_key]["cost"] += record.cost
        
        return model_stats

    def _calculate_provider_statistics(self, records: List) -> Dict[str, Any]:
        """计算提供商统计数据"""
        provider_stats = {}
        for record in records:
            provider_key = record.provider_id.value if hasattr(record.provider_id, 'value') else str(record.provider_id)
            if provider_key not in provider_stats:
                provider_stats[provider_key] = {
                    "requests": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "cached_tokens": 0,
                    "audio_tokens": 0,
                    "reasoning_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0
                }
            
            provider_stats[provider_key]["requests"] += 1
            provider_stats[provider_key]["prompt_tokens"] += record.prompt_tokens
            provider_stats[provider_key]["completion_tokens"] += record.completion_tokens
            provider_stats[provider_key]["cached_tokens"] += record.cached_tokens
            provider_stats[provider_key]["audio_tokens"] += record.audio_tokens
            provider_stats[provider_key]["reasoning_tokens"] += record.reasoning_tokens
            provider_stats[provider_key]["total_tokens"] += record.total_tokens
            provider_stats[provider_key]["cost"] += record.cost
        
        return provider_stats

    def _format_statistics_response(self, statistics: Dict[str, Any], 
                                  start_date: Optional[datetime], 
                                  end_date: Optional[datetime]) -> Dict[str, Any]:
        """格式化统计响应"""
        summary = statistics["summary"]
        model_stats = statistics["model_stats"]
        provider_stats = statistics["provider_stats"]
        
        # 转换模型统计为列表格式（兼容前端）
        by_model = []
        for model_name, stats in model_stats.items():
            by_model.append({
                "model_name": model_name,
                "prompt_tokens": stats["prompt_tokens"],
                "completion_tokens": stats["completion_tokens"],
                "cached_tokens": stats["cached_tokens"],
                "audio_tokens": stats["audio_tokens"],
                "reasoning_tokens": stats["reasoning_tokens"],
                "total_tokens": stats["total_tokens"],
                "cost": round(stats["cost"], 6),
                "requests": stats["requests"]
            })
        
        # 转换提供商统计为列表格式
        by_provider = []
        for provider_id, stats in provider_stats.items():
            by_provider.append({
                "provider_id": provider_id,
                "prompt_tokens": stats["prompt_tokens"],
                "completion_tokens": stats["completion_tokens"],
                "cached_tokens": stats["cached_tokens"],
                "audio_tokens": stats["audio_tokens"],
                "reasoning_tokens": stats["reasoning_tokens"],
                "total_tokens": stats["total_tokens"],
                "cost": round(stats["cost"], 6),
                "requests": stats["requests"]
            })
        
        # 返回前端期望的格式：顶层包含summary和by_model
        return {
            "summary": summary,
            "by_model": by_model,
            "by_provider": by_provider,
            # 保持向后兼容
            "total_requests": statistics["total_requests"],
            "total_tokens": statistics["total_tokens"],
            "total_prompt_tokens": statistics["total_prompt_tokens"],
            "total_completion_tokens": statistics["total_completion_tokens"],
            "total_cost": statistics["total_cost"],
            "model_statistics": statistics["model_statistics"],
            "period": {
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None
            }
        }
    
    def delete_old_records(self, days: int = 30) -> int:
        """删除指定天数之前的记录，返回删除的记录数量"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # 获取要删除的记录数量
            records_to_delete = self.usage_repository.find_by_criteria(
                end_date=cutoff_date
            )
            count = len(records_to_delete)
            
            if count == 0:
                logger.info(f"没有找到{days}天前的记录")
                return 0
            
            # 删除记录
            for record in records_to_delete:
                self.usage_repository.delete(record.id)
            
            logger.info(f"删除了{count}条{days}天前的使用记录")
            return count
            
        except Exception as e:
            logger.error(f"删除旧记录失败: {str(e)}", exc_info=True)
            raise e
    
    def clear_all_records(self) -> int:
        """清空所有使用记录，返回删除的记录数量"""
        try:
            # 获取所有记录数量
            all_records = self.usage_repository.find_by_criteria()
            count = len(all_records)
            
            if count == 0:
                logger.info("没有记录需要清空")
                return 0
            
            # 删除所有记录
            for record in all_records:
                self.usage_repository.delete(record.id)
            
            logger.info(f"清空了所有{count}条使用记录")
            return count
            
        except Exception as e:
            logger.error(f"清空记录失败: {str(e)}", exc_info=True)
            raise e
    
    def get_usage_records(self, limit: int = 100, offset: int = 0,
                         model_name: Optional[str] = None,
                         provider_id: Optional[str] = None,
                         user_id: Optional[str] = None,
                         filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """获取使用记录"""
        try:
            # 如果提供了filters参数，优先使用filters中的值
            if filters:
                model_name = filters.get('model_name', model_name)
                virtual_model_name = filters.get('virtual_model_name')  # 获取虚拟模型名称筛选条件
                provider_id = filters.get('provider_id', provider_id)
                user_id = filters.get('user_id', user_id)
                start_date = filters.get('start_date')
                end_date = filters.get('end_date')
            else:
                virtual_model_name = None
                start_date = None
                end_date = None
                
            # 转换参数为正确的类型
            provider_id_obj = ProviderId(provider_id) if provider_id else None
            user_id_obj = UserId(user_id) if user_id else None
            
            # 构建筛选条件字典
            criteria = {
                'model_name': model_name,
                'virtual_model_name': virtual_model_name,  # 添加虚拟模型名称筛选条件
                'provider_id': provider_id_obj,
                'user_id': user_id_obj,
                'start_date': start_date,
                'end_date': end_date,
                'limit': limit,
                'offset': offset
            }
            
            # 移除值为None的筛选条件
            criteria = {k: v for k, v in criteria.items() if v is not None}
            
            records = self.usage_repository.find_by_criteria(**criteria)
            
            return [
                {
                    "id": record.id,
                    "model_name": record.model_name,
                    "virtual_model_name": record.virtual_model_name,
                    "provider_id": record.provider_id.value if hasattr(record.provider_id, 'value') else str(record.provider_id),
                    "user_id": record.user_id.value if record.user_id and hasattr(record.user_id, 'value') else (str(record.user_id) if record.user_id else None),
                    "prompt_tokens": record.prompt_tokens,
                    "completion_tokens": record.completion_tokens,
                    "total_tokens": record.total_tokens,
                    "cached_tokens": record.cached_tokens,
                    "audio_tokens": record.audio_tokens,
                    "reasoning_tokens": record.reasoning_tokens,
                    "cost": record.cost,
                    "request_id": record.request_id,
                    "mode": record.mode.value,
                    "timestamp": record.timestamp.isoformat()
                }
                for record in records
            ]
            
        except Exception as e:
            logger.error(f"获取使用记录失败: {str(e)}", exc_info=True)
            return []
    
    def delete_old_records(self, days: int = 30) -> int:
        """删除旧的使用记录"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            deleted_count = self.usage_repository.delete_before_date(cutoff_date)
            logger.info(f"删除了 {deleted_count} 条 {days} 天前的使用记录")
            return deleted_count
        except Exception as e:
            logger.error(f"删除旧记录失败: {str(e)}", exc_info=True)
            return 0
    
    def clear_all_records(self) -> int:
        """清空所有使用记录"""
        try:
            deleted_count = self.usage_repository.delete_all()
            logger.info(f"清空了所有使用记录，共 {deleted_count} 条")
            return deleted_count
        except Exception as e:
            logger.error(f"清空记录失败: {str(e)}", exc_info=True)
            return 0
    
    def count_usage_records(self, model_name: Optional[str] = None,
                           provider_id: Optional[str] = None,
                           user_id: Optional[str] = None,
                           filters: Optional[Dict[str, Any]] = None) -> int:
        """统计使用记录数量"""
        try:
            # 如果提供了filters参数，优先使用filters中的值
            if filters:
                model_name = filters.get('model_name', model_name)
                virtual_model_name = filters.get('virtual_model_name')
                provider_id = filters.get('provider_id', provider_id)
                user_id = filters.get('user_id', user_id)
                start_date = filters.get('start_date')
                end_date = filters.get('end_date')
            else:
                virtual_model_name = None
                start_date = None
                end_date = None
                
            # 转换参数为正确的类型
            provider_id_obj = ProviderId(provider_id) if provider_id else None
            user_id_obj = UserId(user_id) if user_id else None
            
            # 构建筛选条件字典
            criteria = {
                'model_name': model_name,
                'virtual_model_name': virtual_model_name,
                'provider_id': provider_id_obj,
                'user_id': user_id_obj,
                'start_date': start_date,
                'end_date': end_date
            }
            
            # 移除值为None的筛选条件
            criteria = {k: v for k, v in criteria.items() if v is not None}
             
            return self.usage_repository.count_by_criteria(**criteria)
            
        except Exception as e:
            logger.error(f"统计使用记录数量失败: {str(e)}", exc_info=True)
            return 0
    
    def get_usage_summary(self, start_date: Optional[str] = None,
                         end_date: Optional[str] = None,
                         model_name: Optional[str] = None,
                         provider_id: Optional[str] = None,
                         user_id: Optional[str] = None) -> Dict[str, Any]:
        """获取用量统计摘要（兼容旧API）"""
        try:
            # 转换日期字符串为datetime对象
            start_dt = None
            end_dt = None
            if start_date:
                from datetime import datetime
                start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            if end_date:
                from datetime import datetime
                end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            
            # 调用现有的get_usage_statistics方法
            return self.get_usage_statistics(
                start_date=start_dt,
                end_date=end_dt,
                model_name=model_name,
                provider_id=provider_id,
                user_id=user_id
            )
        except Exception as e:
            logger.error(f"获取用量统计摘要失败: {str(e)}", exc_info=True)
            return {"error": str(e)}