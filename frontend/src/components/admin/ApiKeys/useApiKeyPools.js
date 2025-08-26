import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';
import { message } from 'antd';

// API Keys 相关的自定义 Hooks
export const useApiKeyPools = () => {
  return useQuery({
    queryKey: ['apiKeyPools'],
    queryFn: async () => {
      const response = await api.getApiKeyPools();
      if (!response.ok) {
        throw new Error('Failed to fetch API key pools');
      }
      const result = await response.json();
      
      // 确保返回的数据结构正确
      if (!result || typeof result !== 'object') {
        return [];
      }
      
      // 如果数据在 data 字段中，使用 data 字段
      if (result.data && Array.isArray(result.data)) {
        // 确保每个API Key都有必要的字段
        return result.data.map(key => ({
          ...key,
          enabled: key.enabled !== undefined ? key.enabled : true,
          provider_enabled: key.provider_enabled !== undefined ? key.provider_enabled : true,
          api_key_enabled: key.api_key_enabled !== undefined ? key.api_key_enabled : true,
        }));
      }
      
      // 如果数据本身就是数组，直接返回
      if (Array.isArray(result)) {
        // 确保每个API Key都有必要的字段
        return result.map(key => ({
          ...key,
          enabled: key.enabled !== undefined ? key.enabled : true,
          provider_enabled: key.provider_enabled !== undefined ? key.provider_enabled : true,
          api_key_enabled: key.api_key_enabled !== undefined ? key.api_key_enabled : true,
        }));
      }
      
      // 其他情况返回空数组
      return [];
    },
  });
};

export const useDeleteApiKey = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (keyId) => {
      const response = await api.deleteApiKeyPools(keyId);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete API key');
      }
      return keyId;
    },
    onSuccess: (_, keyId) => {
      // 更新缓存
      queryClient.setQueryData(['apiKeyPools'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.filter(key => key.id !== keyId);
      });
      message.success(`API Key ${keyId} 删除成功！`);
    },
    onError: (error) => {
      console.error("删除 API Key 失败:", error);
      message.error(`删除 API Key 失败: ${error.message}`);
    },
  });
};

export const useSaveApiKey = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ values, editingKey }) => {
      let response;
      if (editingKey) {
        // 更新现有 API Key
        response = await api.updateApiKeyPools(editingKey, values);
      } else {
        // 添加新 API Key
        response = await api.createApiKeyPools(values);
      }
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Operation failed');
      }
      
      return response.json();
    },
    onSuccess: (_, { editingKey: key }) => {
      // 使 apiKeyPools 查询失效，触发重新获取
      queryClient.invalidateQueries(['apiKeyPools']);
      message.success(key ? 'API Key 更新成功！' : 'API Key 添加成功！');
    },
    onError: (error, { editingKey: key }) => {
      console.error("操作失败:", error);
      message.error(`操作失败: ${error.message}`);
    },
  });
};

export const useToggleApiKey = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, enabled }) => {
      // 获取当前状态以获取完整数据
      const apiKeyPools = queryClient.getQueryData(['apiKeyPools']) || [];
      const currentKey = apiKeyPools.find(key => key.id === id);
      
      if (!currentKey) {
        throw new Error('未找到对应的 API Key。');
      }
      
      const response = await api.updateApiKeyPools(id, { 
        enabled, 
        provider_id: currentKey.provider_id, 
        api_key: currentKey.api_key 
      });
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to toggle API key');
      }
      
      return { id, enabled };
    },
    onSuccess: ({ id, enabled }) => {
      // 更新缓存中的数据
      queryClient.setQueryData(['apiKeyPools'], (oldData) => {
        if (!oldData) return oldData;
        return oldData.map(key => 
          key.id === id ? { ...key, enabled } : key
        );
      });
      message.success(`API Key 已${enabled ? '启用' : '禁用'}！`);
    },
    onError: (error) => {
      console.error("切换启用状态失败:", error);
      message.error(`切换启用状态失败: ${error.message}`);
    },
  });
};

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
        ...provider,
        enabled: provider.enabled !== undefined ? provider.enabled : true,
        api_base: provider.api_base || '',
        models_url: provider.models_url || '',
        method: provider.method || 'POST',
        timeout: provider.timeout !== undefined ? provider.timeout : 30,
      }));
    },
  });
};