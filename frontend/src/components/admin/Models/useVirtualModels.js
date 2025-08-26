import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';
import { message } from 'antd';

// Virtual Models 相关的自定义 Hooks
export const useVirtualModels = () => {
  return useQuery({
    queryKey: ['virtualModels'],
    queryFn: async () => {
      const response = await api.getVirtualModels({ include_disabled: 'true' });
      if (!response.ok) {
        throw new Error('Failed to fetch virtual models');
      }
      const result = await response.json();
      
      // 确保返回的数据结构正确
      if (!result || typeof result !== 'object') {
        return [];
      }
      
      // 如果数据是对象且包含data字段，返回data字段
      if (result.data && Array.isArray(result.data)) {
        // 确保每个虚拟模型都有必要的字段
        return result.data.map(model => ({
          ...model,
          enabled: model.enabled !== undefined ? model.enabled : true,
          selected: model.selected !== undefined ? model.selected : false,
        }));
      }
      
      // 如果数据本身就是数组，直接返回
      if (Array.isArray(result)) {
        // 确保每个虚拟模型都有必要的字段
        return result.map(model => ({
          ...model,
          enabled: model.enabled !== undefined ? model.enabled : true,
          selected: model.selected !== undefined ? model.selected : false,
        }));
      }
      
      // 其他情况返回空数组
      return [];
    },
  });
};

export const useVirtualModel = (virtualModelId) => {
  return useQuery({
    queryKey: ['virtualModel', virtualModelId],
    queryFn: async () => {
      const response = await api.getVirtualModel(virtualModelId);
      if (!response.ok) {
        throw new Error('Failed to fetch virtual model');
      }
      return response.json();
    },
    enabled: !!virtualModelId,
  });
};

export const useCreateVirtualModel = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (data) => {
      const response = await api.createVirtualModel(data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to create virtual model');
      }
      return response.json();
    },
    onSuccess: () => {
      // 使 virtualModels 查询失效，触发重新获取
      queryClient.invalidateQueries(['virtualModels']);
      message.success('虚拟模型创建成功！');
    },
    onError: (error) => {
      console.error("创建虚拟模型失败:", error);
      message.error(`创建虚拟模型失败: ${error.message}`);
    },
  });
};

export const useUpdateVirtualModel = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }) => {
      const response = await api.updateVirtualModel(id, data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to update virtual model');
      }
      return response.json();
    },
    onSuccess: (_, { id }) => {
      // 使相关查询失效
      queryClient.invalidateQueries(['virtualModels']);
      queryClient.invalidateQueries(['virtualModel', id]);
      message.success('虚拟模型更新成功！');
    },
    onError: (error) => {
      console.error("更新虚拟模型失败:", error);
      message.error(`更新虚拟模型失败: ${error.message}`);
    },
  });
};

export const useDeleteVirtualModel = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id) => {
      const response = await api.deleteVirtualModel(id);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete virtual model');
      }
      return id;
    },
    onSuccess: (_, id) => {
      // 更新缓存
      queryClient.setQueryData(['virtualModels'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.filter(model => model.id !== id);
      });
      message.success(`虚拟模型 ${id} 删除成功！`);
    },
    onError: (error) => {
      console.error("删除虚拟模型失败:", error);
      message.error(`删除虚拟模型失败: ${error.message}`);
    },
  });
};

export const useToggleVirtualModel = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, enabled }) => {
      const response = await api.toggleVirtualModel(id, { enabled });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to toggle virtual model');
      }
      return { id, enabled, ...await response.json() };
    },
    onSuccess: ({ id, enabled }) => {
      // 更新缓存中的数据
      queryClient.setQueryData(['virtualModels'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.map(model => 
          model.id === id ? { ...model, enabled } : model
        );
      });
      message.success(`虚拟模型已${enabled ? '启用' : '禁用'}！`);
    },
    onError: (error) => {
      console.error("切换虚拟模型状态失败:", error);
      message.error(`切换虚拟模型状态失败: ${error.message}`);
    },
  });
};

export const useSelectVirtualModel = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id) => {
      const response = await api.selectVirtualModel(id);
      const result = await response.json();
      
      if (!response.ok) {
        throw new Error(result.error || 'Failed to select virtual model');
      }
      
      return { id, ...result };
    },
    onSuccess: (data) => {
      const { id, selected_model_id } = data;
      
      // 更新缓存中的数据
      queryClient.setQueryData(['virtualModels'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.map(model => 
          ({ ...model, selected: model.id === id })
        );
      });
      
      // 显示选中的具体模型信息
      if (selected_model_id) {
        message.success(`虚拟模型选择成功！已选中模型: ${selected_model_id}`);
      } else {
        message.success('虚拟模型选择成功！');
      }
    },
    onError: (error) => {
      console.error("选择虚拟模型失败:", error);
      message.error(`选择虚拟模型失败: ${error.message}`);
    },
  });
};

// 新增：更新模型指标的Hook
export const useUpdateModelMetrics = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ modelId, metricsData }) => {
      const response = await api.updateModelMetrics(modelId, metricsData);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to update model metrics');
      }
      return response.json();
    },
    onSuccess: () => {
      // 使 models 查询失效，触发重新获取
      queryClient.invalidateQueries(['models']);
      message.success('模型指标更新成功！');
    },
    onError: (error) => {
      console.error("更新模型指标失败:", error);
      message.error(`更新模型指标失败: ${error.message}`);
    },
  });
};