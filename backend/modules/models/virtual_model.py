import json

import uuid
from typing import Optional, List, Dict, Any
from sqlalchemy import Column, String, Text, Boolean, Integer
from sqlalchemy.ext.declarative import declarative_base

# 导入错误跟踪器
from .virtual_model_error_tracker import VirtualModelErrorTracker
# 导入Repository和领域实体
from ..core.onion.interfaces import VirtualModelRepository, ModelRepository
from ..core.onion.domain import VirtualModelEntity, VirtualModelId, VirtualModelStrategy

from modules.utils.global_logger import get_logger

logger = get_logger('models.virtual_model')

# 定义数据库模型
Base = declarative_base()

class VirtualModelDB(Base):
    """虚拟模型数据库模型"""
    __tablename__ = 'virtual_models'
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    model_ids = Column(Text, nullable=False)  # JSON格式存储模型ID列表
    enabled = Column(Boolean, default=True)
    strategy = Column(String, default="round_robin")  # 策略: round_robin, random等
    
    def __repr__(self):
        return f"<VirtualModelDB(id='{self.id}', name='{self.name}')>"

class VirtualModelManager:
    def __init__(self, virtual_model_repository: VirtualModelRepository, error_tracker: VirtualModelErrorTracker, model_repository: 'ModelRepository'):
        self.virtual_model_repository = virtual_model_repository
        self.error_tracker = error_tracker
        self.model_repository = model_repository
        # 内存中的轮询计数器
        self._round_robin_counters = {}
        logger.info("VirtualModelManager initialized with Repository pattern")

    def get_all_virtual_models(self, include_disabled=False, search_query=None):
        """获取所有虚拟模型"""
        try:
            virtual_models = self.virtual_model_repository.find_all(include_disabled=include_disabled, search_query=search_query)
            
            result = []
            for vm in virtual_models:
                result.append({
                    "id": vm.id.value,
                    "name": vm.name,
                    "description": vm.description,
                    "model_ids": vm.model_ids,
                    "enabled": vm.enabled,
                    "strategy": vm.strategy.value
                })
            return result
        except Exception as e:
            logger.error(f"获取虚拟模型列表失败: {str(e)}")
            raise

    def get_virtual_model(self, virtual_model_id):
        """获取单个虚拟模型"""
        try:
            vm = self.virtual_model_repository.find_by_id(virtual_model_id)
            if vm:
                return {
                    "id": vm.id.value,
                    "name": vm.name,
                    "description": vm.description,
                    "model_ids": vm.model_ids,
                    "enabled": vm.enabled,
                    "strategy": vm.strategy.value
                }
            return None
        except Exception as e:
            logger.error(f"获取虚拟模型 {virtual_model_id} 失败: {str(e)}")
            raise

    def add_virtual_model(self, virtual_model_data):
        """添加虚拟模型"""
        try:
            vm_id = virtual_model_data.get("id")
            if vm_id:
                vm_id_obj = VirtualModelId(vm_id)
            else:
                vm_id_obj = VirtualModelId.generate()
            
            name = virtual_model_data.get("name")
            description = virtual_model_data.get("description", "")
            model_ids = virtual_model_data.get("model_ids", [])
            enabled = virtual_model_data.get("enabled", True)
            strategy_str = virtual_model_data.get("strategy", "round_robin")
            
            if not name:
                raise ValueError("虚拟模型名称不能为空")
            
            # 检查是否已存在
            existing_vm = self.virtual_model_repository.find_by_id(vm_id_obj.value)
            if existing_vm:
                raise ValueError(f"虚拟模型 {vm_id_obj.value} 已存在")
            
            # 创建领域实体
            virtual_model = VirtualModelEntity(
                id=vm_id_obj,
                name=name,
                description=description,
                model_ids=model_ids,
                enabled=enabled,
                strategy=VirtualModelStrategy(strategy_str)
            )
            
            # 保存到仓储
            saved_vm = self.virtual_model_repository.save(virtual_model)
            logger.info(f"虚拟模型 {saved_vm.id.value} 添加成功")
            
            return {
                "id": saved_vm.id.value,
                "name": saved_vm.name,
                "description": saved_vm.description,
                "model_ids": saved_vm.model_ids,
                "enabled": saved_vm.enabled,
                "strategy": saved_vm.strategy.value
            }
        except Exception as e:
            logger.error(f"添加虚拟模型失败: {str(e)}")
            raise

    def update_virtual_model(self, virtual_model_id, virtual_model_data):
        """更新虚拟模型"""
        try:
            vm = self.virtual_model_repository.find_by_id(virtual_model_id)
            if not vm:
                raise ValueError(f"虚拟模型 {virtual_model_id} 不存在")
            
            if "name" in virtual_model_data:
                vm.name = virtual_model_data["name"]
            if "description" in virtual_model_data:
                vm.description = virtual_model_data["description"]
            if "model_ids" in virtual_model_data:
                vm.model_ids = virtual_model_data["model_ids"]
            if "enabled" in virtual_model_data:
                if virtual_model_data["enabled"]:
                    vm.enable()
                else:
                    vm.disable()
            if "strategy" in virtual_model_data:
                vm.update_strategy(VirtualModelStrategy(virtual_model_data["strategy"]))
            
            updated_vm = self.virtual_model_repository.update(vm)
            logger.info(f"虚拟模型 {virtual_model_id} 更新成功")
            
            return {
                "id": updated_vm.id.value,
                "name": updated_vm.name,
                "description": updated_vm.description,
                "model_ids": updated_vm.model_ids,
                "enabled": updated_vm.enabled,
                "strategy": updated_vm.strategy.value
            }
        except Exception as e:
            logger.error(f"更新虚拟模型 {virtual_model_id} 失败: {str(e)}")
            raise

    def delete_virtual_model(self, virtual_model_id):
        """删除虚拟模型"""
        try:
            vm = self.virtual_model_repository.find_by_id(virtual_model_id)
            if not vm:
                raise ValueError(f"虚拟模型 {virtual_model_id} 不存在")
            
            success = self.virtual_model_repository.delete(virtual_model_id)
            if success:
                logger.info(f"虚拟模型 {virtual_model_id} 删除成功")
            return success
        except Exception as e:
            logger.error(f"删除虚拟模型 {virtual_model_id} 失败: {str(e)}")
            raise

    def toggle_virtual_model_enabled(self, virtual_model_id, enabled):
        """切换虚拟模型启用状态"""
        try:
            vm = self.virtual_model_repository.find_by_id(virtual_model_id)
            if not vm:
                raise ValueError(f"虚拟模型 {virtual_model_id} 不存在")
            
            if enabled:
                vm.enable()
            else:
                vm.disable()
            
            self.virtual_model_repository.update(vm)
            logger.info(f"虚拟模型 {virtual_model_id} 启用状态设置为 {enabled}")
            return True
        except Exception as e:
            logger.error(f"切换虚拟模型 {virtual_model_id} 启用状态失败: {str(e)}")
            raise

    def select_model_from_virtual(self, virtual_model_id):
        """从虚拟模型中选择一个实际模型"""
        try:
            vm = self.virtual_model_repository.find_by_id(virtual_model_id)
            if not vm or not vm.enabled:
                raise ValueError(f"虚拟模型 {virtual_model_id} 不存在或已被禁用")
            
            model_ids = vm.model_ids
            if not model_ids:
                raise ValueError(f"虚拟模型 {virtual_model_id} 没有关联的模型")
            
            # 根据策略选择模型，但只选择启用的模型
            # 先检查关联的模型是否存在
            all_models = self.model_repository.find_by_ids(model_ids, enabled_only=False)
            existing_model_ids = [model.id.value for model in all_models]
            
            # 找出不存在的模型
            missing_model_ids = [mid for mid in model_ids if mid not in existing_model_ids]
            if missing_model_ids:
                if len(missing_model_ids) == len(model_ids):
                    raise ValueError(f"虚拟模型 {virtual_model_id} 关联的所有模型都不存在: {missing_model_ids}")
                else:
                    logger.warning(f"虚拟模型 {virtual_model_id} 关联的部分模型不存在: {missing_model_ids}")
            
            # 再获取启用的模型
            enabled_models = self.model_repository.find_by_ids(model_ids, enabled_only=True)
            enabled_model_ids = [model.id.value for model in enabled_models]
            
            # 检查是否有启用的模型
            if not enabled_model_ids:
                if existing_model_ids:
                    raise ValueError(f"虚拟模型 {virtual_model_id} 关联的模型均已被禁用")
                else:
                    raise ValueError(f"虚拟模型 {virtual_model_id} 关联的模型不存在")
            
            # 排除最近有错误的模型
            filtered_model_ids = self._filter_error_models(virtual_model_id, enabled_model_ids)
            
            # 如果所有模型都被排除了，则使用原始的启用模型列表
            if not filtered_model_ids:
                logger.warning(f"虚拟模型 {virtual_model_id} 的所有模型最近都有错误，使用原始启用的模型列表")
                filtered_model_ids = enabled_model_ids
            
            # 根据策略从过滤后的模型中选择
            if vm.strategy == VirtualModelStrategy.ROUND_ROBIN:
                # 轮询策略
                return self._round_robin_select(filtered_model_ids, virtual_model_id)
            elif vm.strategy == VirtualModelStrategy.RANDOM:
                # 随机策略
                import random
                return random.choice(filtered_model_ids)
            else:
                # 默认使用第一个过滤后的模型
                return filtered_model_ids[0]
        except Exception as e:
            logger.error(f"从虚拟模型 {virtual_model_id} 选择模型失败: {str(e)}")
            raise
            
    def _filter_error_models(self, virtual_model_id: str, model_ids: list) -> list:
        """
        过滤掉最近有错误的模型
        
        :param virtual_model_id: 虚拟模型ID
        :param model_ids: 候选模型ID列表
        :return: 过滤后的模型ID列表
        """
        try:
            # 获取错误统计信息
            error_stats = self.error_tracker.get_error_stats(virtual_model_id, hours=24)
            
            # 过滤掉错误次数超过阈值的模型
            filtered_model_ids = []
            for model_id in model_ids:
                # 检查是否应该排除该模型
                should_exclude = self.error_tracker.should_exclude_model(
                    virtual_model_id, model_id, hours=24, error_threshold=3
                )
                
                if not should_exclude:
                    filtered_model_ids.append(model_id)
                else:
                    logger.info(f"从虚拟模型 {virtual_model_id} 中排除错误模型: {model_id}")
                    
            return filtered_model_ids
        except Exception as e:
            logger.error(f"过滤错误模型时出错: {str(e)}")
            # 出错时返回原始模型列表
            return model_ids

    def _round_robin_select(self, model_ids, virtual_model_id):
        """轮询选择模型"""
        try:
            # 获取或初始化计数器
            if virtual_model_id not in self._round_robin_counters:
                self._round_robin_counters[virtual_model_id] = -1
            
            # 更新索引并选择模型
            self._round_robin_counters[virtual_model_id] = (self._round_robin_counters[virtual_model_id] + 1) % len(model_ids)
            selected_model_id = model_ids[self._round_robin_counters[virtual_model_id]]
            
            return selected_model_id
        except Exception as e:
            logger.error(f"轮询选择模型时出错: {str(e)}")
            # 出错时回退到随机选择
            import random
            return random.choice(model_ids)