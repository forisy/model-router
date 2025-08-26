import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';
import { message } from 'antd';

// Providers 相关的自定义 Hooks
export const useProviders = () => {
  return useQuery({
    queryKey: ['providers'],
    queryFn: async () => {
      const response = await api.getProviders();
      if (!response.ok) {
        throw new Error('Failed to fetch providers');
      }
      const providers = await response.json();
      // 确保每个提供商都有必要的字段
      return providers.map(provider => ({
        id: provider.id || '',
        name: provider.name || provider.id || '',
        api_style: provider.api_style || 'openai',
        enabled: provider.enabled !== undefined ? provider.enabled : true,
        api_base: provider.api_base || '',
        models_url: provider.models_url || '',
        method: provider.method || 'POST',
        timeout: provider.timeout !== undefined ? provider.timeout : 30,
        proxy: provider.proxy || {},
        endpoints: provider.endpoints || {},
        ...provider // 保留其他字段
      }));
    },
  });
};

export const useProvider = (providerId) => {
  return useQuery({
    queryKey: ['provider', providerId],
    queryFn: async () => {
      const response = await api.getProvider(providerId);
      if (!response.ok) {
        throw new Error('Failed to fetch provider');
      }
      return response.json();
    },
    enabled: !!providerId,
  });
};

export const useCreateProvider = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (data) => {
      const response = await api.createProvider(data);
      if (!response.ok) {
        let errorMessage = 'Failed to create provider';
        try {
          const errorData = await response.json();
          errorMessage = errorData.error || errorMessage;
        } catch (error) {
          // 如果解析 JSON 失败，使用状态文本或默认消息
          errorMessage = response.statusText || errorMessage;
        }
        throw new Error(errorMessage);
      }
      return response.json();
    },
    onSuccess: () => {
      // 使 providers 查询失效，触发重新获取
      queryClient.invalidateQueries({ queryKey: ['providers'] });
      message.success('提供商创建成功！');
    },
    onError: (error) => {
      console.error("创建提供商失败:", error);
      message.error(`创建提供商失败: ${error.message || '未知错误'}`);
    },
  });
};

export const useUpdateProvider = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }) => {
      const response = await api.updateProvider(id, data);
      if (!response.ok) {
        let errorMessage = 'Failed to update provider';
        try {
          const errorData = await response.json();
          errorMessage = errorData.error || errorMessage;
        } catch (error) {
          // 如果解析 JSON 失败，使用状态文本或默认消息
          errorMessage = response.statusText || errorMessage;
        }
        throw new Error(errorMessage);
      }
      return response.json();
    },
    onSuccess: (_, { id }) => {
      // 使相关查询失效
      queryClient.invalidateQueries({ queryKey: ['providers'] });
      queryClient.invalidateQueries({ queryKey: ['provider', id] });
      message.success('提供商更新成功！');
    },
    onError: (error) => {
      console.error("更新提供商失败:", error);
      message.error(`更新提供商失败: ${error.message || '未知错误'}`);
    },
  });
};

export const useDeleteProvider = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id) => {
      const response = await api.deleteProvider(id);
      if (!response.ok) {
        let errorMessage = 'Failed to delete provider';
        try {
          const errorData = await response.json();
          errorMessage = errorData.error || errorMessage;
        } catch (error) {
          // 如果解析 JSON 失败，使用状态文本或默认消息
          errorMessage = response.statusText || errorMessage;
        }
        throw new Error(errorMessage);
      }
      return id;
    },
    onSuccess: (_, id) => {
      // 更新缓存
      queryClient.setQueryData(['providers'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.filter(provider => provider.id !== id);
      });
      message.success(`提供商 ${id} 删除成功！`);
    },
    onError: (error) => {
      console.error("删除提供商失败:", error);
      message.error(`删除提供商失败: ${error.message || '未知错误'}`);
    },
  });
};