import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';
import { message } from 'antd';

// API Keys 相关的自定义 Hooks
export const useApiKeys = () => {
  return useQuery({
    queryKey: ['apiKeys'],
    queryFn: async () => {
      const response = await api.getApiKeys();
      if (!response.ok) {
        throw new Error('Failed to fetch API keys');
      }
      const result = await response.json();
      
      // 确保返回的数据结构正确
      if (!result || typeof result !== 'object') {
        return [];
      }
      
      // 如果数据是对象且包含data字段，返回data字段
      if (result.data && Array.isArray(result.data)) {
        return result.data;
      }
      
      // 如果数据本身就是数组，直接返回（兼容旧格式）
      if (Array.isArray(result)) {
        return result;
      }
      
      // 其他情况返回空数组
      return [];
    },
  });
};

export const useCreateApiKey = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (data) => {
      const response = await api.createApiKey(data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to create API key');
      }
      return response.json();
    },
    onSuccess: () => {
      // 使 apiKeys 查询失效，触发重新获取
      queryClient.invalidateQueries(['apiKeys']);
      message.success('API密钥创建成功！');
    },
    onError: (error) => {
      console.error("创建 API 密钥失败:", error);
      message.error(`创建 API 密钥失败: ${error.message}`);
    },
  });
};

export const useUpdateApiKey = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }) => {
      const response = await api.updateApiKey(id, data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to update API key');
      }
      return response.json();
    },
    onSuccess: (_, { id }) => {
      // 使相关查询失效
      queryClient.invalidateQueries(['apiKeys']);
      queryClient.invalidateQueries(['apiKey', id]);
      message.success('API密钥更新成功！');
    },
    onError: (error) => {
      console.error("更新 API 密钥失败:", error);
      message.error(`更新 API 密钥失败: ${error.message}`);
    },
  });
};

export const useDeleteApiKey = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id) => {
      const response = await api.deleteApiKey(id);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete API key');
      }
      return id;
    },
    onSuccess: (_, id) => {
      // 更新缓存
      queryClient.setQueryData(['apiKeys'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.filter(key => key.id !== id);
      });
      message.success(`API密钥删除成功！`);
    },
    onError: (error) => {
      console.error("删除 API 密钥失败:", error);
      message.error(`删除 API 密钥失败: ${error.message}`);
    },
  });
};

export const useToggleApiKey = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, is_active }) => {
      const response = await api.updateApiKey(id, { is_active });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to toggle API key');
      }
      return { id, is_active, ...await response.json() };
    },
    onSuccess: ({ id, is_active }) => {
      // 更新缓存中的数据
      queryClient.setQueryData(['apiKeys'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.map(key => 
          key.id === id ? { ...key, is_active } : key
        );
      });
      message.success(`API密钥已${is_active ? '启用' : '禁用'}！`);
    },
    onError: (error) => {
      console.error("切换 API 密钥状态失败:", error);
      message.error(`切换 API 密钥状态失败: ${error.message}`);
    },
  });
};