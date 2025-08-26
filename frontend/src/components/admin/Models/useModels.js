import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';

// Models 相关的自定义 Hooks
export const useModels = (params = {}) => {
  return useQuery({
    queryKey: ['models', params],
    queryFn: async () => {
      const response = await api.getModels(params);
      if (!response.ok) {
        throw new Error('Failed to fetch models');
      }
      const result = await response.json();
      
      // 确保返回的数据结构正确
      if (!result || typeof result !== 'object') {
        return { data: [], pagination: null };
      }
      
      // 如果数据是对象且包含data字段，返回完整的分页结构
      if (result.data && Array.isArray(result.data)) {
        // 确保每个模型都有必要的字段
        const processedData = result.data.map(model => ({
          ...model,
          enabled: model.enabled !== undefined ? model.enabled : true,
          deleted: model.deleted !== undefined ? model.deleted : false,
          stream: model.stream !== undefined ? model.stream : false,
        }));
        
        return {
          data: processedData,
          pagination: result.pagination || null
        };
      }
      
      // 如果数据本身就是数组，直接返回（兼容旧格式）
      if (Array.isArray(result)) {
        // 确保每个模型都有必要的字段
        const processedData = result.map(model => ({
          ...model,
          enabled: model.enabled !== undefined ? model.enabled : true,
          deleted: model.deleted !== undefined ? model.deleted : false,
          stream: model.stream !== undefined ? model.stream : false,
        }));
        
        return {
          data: processedData,
          pagination: null
        };
      }
      
      // 其他情况返回空数据
      return { data: [], pagination: null };
    },
  });
};

export const useModel = (modelId) => {
  return useQuery({
    queryKey: ['model', modelId],
    queryFn: async () => {
      const response = await api.getModel(modelId);
      if (!response.ok) {
        throw new Error('Failed to fetch model');
      }
      return response.json();
    },
    enabled: !!modelId,
  });
};

export const useCreateModel = (message) => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (data) => {
      const response = await api.createModel(data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to create model');
      }
      return response.json();
    },
    onSuccess: () => {
      // 使 models 查询失效，触发重新获取
      queryClient.invalidateQueries(['models']);
      message.success('模型创建成功！');
    },
    onError: (error) => {
      console.error("创建模型失败:", error);
      message.error(`创建模型失败: ${error.message}`);
    },
  });
};

export const useUpdateModel = (message) => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }) => {
      const response = await api.updateModel(id, data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to update model');
      }
      return response.json();
    },
    onSuccess: (_, { id }) => {
      // 使相关查询失效
      queryClient.invalidateQueries(['models']);
      queryClient.invalidateQueries(['model', id]);
      message.success('模型更新成功！');
    },
    onError: (error) => {
      console.error("更新模型失败:", error);
      message.error(`更新模型失败: ${error.message}`);
    },
  });
};

export const useDeleteModel = (message) => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id) => {
      const response = await api.deleteModel(id);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete model');
      }
      return id;
    },
    onSuccess: (_, id) => {
      // 更新缓存
      queryClient.setQueryData(['models'], (oldData) => {
        // 确保 oldData 是数组
        if (!oldData || !Array.isArray(oldData)) return oldData;
        return oldData.filter(model => model.id !== id);
      });
      message.success(`模型 ${id} 删除成功！`);
    },
    onError: (error) => {
      console.error("删除模型失败:", error);
      message.error(`删除模型失败: ${error.message}`);
    },
  });
};

export const useToggleModel = (message) => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, enabled }) => {
      const response = await api.toggleModel(id, { enabled });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to toggle model');
      }
      return { id, enabled, ...await response.json() };
    },
    onSuccess: ({ id, enabled }) => {
      // 更新缓存中的数据
      queryClient.setQueryData(['models'], (oldData) => {
        // 确保 oldData 是数组
        if (!oldData || !Array.isArray(oldData)) return oldData;
        return oldData.map(model => 
          model.id === id ? { ...model, enabled } : model
        );
      });
      message.success(`模型已${enabled ? '启用' : '禁用'}！`);
    },
    onError: (error) => {
      console.error("切换模型状态失败:", error);
      message.error(`切换模型状态失败: ${error.message}`);
    },
  });
};

export const useBatchToggleModels = (message) => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ modelIds, enabled }) => {
      const response = await api.batchToggleModels({ model_ids: modelIds, enabled });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to batch toggle models');
      }
      return { modelIds, enabled, ...await response.json() };
    },
    onSuccess: ({ modelIds, enabled }) => {
      // 更新缓存中的数据
      queryClient.setQueryData(['models'], (oldData) => {
        // 确保 oldData 是数组
        if (!oldData || !Array.isArray(oldData)) return oldData;
        return oldData.map(model => 
          modelIds.includes(model.id) ? { ...model, enabled } : model
        );
      });
      message.success(`已${enabled ? '启用' : '禁用'} ${modelIds.length} 个模型！`);
    },
    onError: (error) => {
      console.error("批量切换模型状态失败:", error);
      message.error(`批量切换模型状态失败: ${error.message}`);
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
    onSuccess: (_, { modelId }) => {
      // 使相关查询失效
      queryClient.invalidateQueries(['models']);
      queryClient.invalidateQueries(['model', modelId]);
      message.success('模型指标更新成功！');
    },
    onError: (error) => {
      console.error("更新模型指标失败:", error);
      message.error(`更新模型指标失败: ${error.message}`);
    },
  });
};