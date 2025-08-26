import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';

// 预置的模式选项
export const presetModes = [
  { value: 'standard', label: '标准模式' },
  { value: 'thinking', label: '深度思考模式' }
];

// Pricing 相关的自定义 Hooks
export const usePricing = () => {
  return useQuery({
    queryKey: ['pricing'],
    queryFn: async () => {
      const response = await api.getPricing();
      if (!response.ok) {
        throw new Error('Failed to fetch pricing');
      }
      const pricingData = await response.json();
      
      // 确保返回的数据结构正确
      if (!pricingData || typeof pricingData !== 'object') {
        return { providers: {} };
      }
      
      // 确保 providers 字段存在
      if (!pricingData.providers || typeof pricingData.providers !== 'object') {
        pricingData.providers = {};
      }
      
      return pricingData;
    },
  });
};

export const useCreatePricing = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (data) => {
      const response = await api.createPricing(data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to create pricing');
      }
      return response.json();
    },
    onSuccess: () => {
      // 使 pricing 查询失效，触发重新获取
      queryClient.invalidateQueries(['pricing']);
      message.success('定价规则创建成功！');
    },
    onError: (error) => {
      console.error("创建定价规则失败:", error);
      message.error(`创建定价规则失败: ${error.message}`);
    },
  });
};

export const useUpdatePricing = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }) => {
      const response = await api.updatePricing(id, data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to update pricing');
      }
      return response.json();
    },
    onSuccess: (_, { id }) => {
      // 使相关查询失效
      queryClient.invalidateQueries(['pricing']);
      message.success('定价规则更新成功！');
    },
    onError: (error) => {
      console.error("更新定价规则失败:", error);
      message.error(`更新定价规则失败: ${error.message}`);
    },
  });
};

export const useDeletePricing = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id) => {
      const response = await api.deletePricing(id);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete pricing');
      }
      return id;
    },
    onSuccess: (_, id) => {
      // 使 pricing 查询失效，触发重新获取
      queryClient.invalidateQueries(['pricing']);
      message.success(`定价规则 ${id} 删除成功！`);
    },
    onError: (error) => {
      console.error("删除定价规则失败:", error);
      message.error(`删除定价规则失败: ${error.message}`);
    },
  });
};

export const useCalculatePricing = () => {
  return useMutation({
    mutationFn: async (data) => {
      const response = await api.calculatePricing(data);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to calculate pricing');
      }
      return response.json();
    },
    onError: (error) => {
      console.error("计算定价失败:", error);
      message.error(`计算定价失败: ${error.message}`);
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
      const providersData = await response.json();
      
      // 转换提供商数据格式
      return providersData.map(provider => ({
        value: provider.id,
        label: provider.id
      }));
    },
  });
};

// 新增的自定义Hooks
export const usePricingConfig = (message) => {
  const { data, isLoading, refetch } = usePricing();
  const queryClient = useQueryClient();
  
  const savePricingConfig = async (config) => {
    try {
      const response = await api.updatePricingConfig(config);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to save pricing config');
      }
      
      // 使 pricing 查询失效，触发重新获取
      await queryClient.invalidateQueries({ queryKey: ['pricing'] });
      message.success('定价配置保存成功！');
      return true;
    } catch (error) {
      console.error('保存定价配置失败:', error);
      message.error(`保存定价配置失败: ${error.message}`);
      return false;
    }
  };
  
  return {
    pricingConfig: data || { providers: {} },
    loading: isLoading,
    fetchPricingConfig: refetch,
    savePricingConfig
  }
};

export const useModelsByProvider = (providerId) => {
  return useQuery({
    queryKey: ['models', providerId],
    queryFn: async () => {
      if (!providerId) return [];
      
      const response = await api.getModelsByProvider(providerId);
      if (!response.ok) {
        throw new Error('Failed to fetch models');
      }
      const modelsData = await response.json();
      
      // 确保返回的数据结构正确
      let modelsArray = [];
      if (!modelsData || typeof modelsData !== 'object') {
        modelsArray = [];
      } else if (modelsData.data && Array.isArray(modelsData.data)) {
        modelsArray = modelsData.data;
      } else if (Array.isArray(modelsData)) {
        modelsArray = modelsData;
      }
      
      // 转换模型数据格式
      return modelsArray.map(model => ({
        value: model.id || model.name,
        label: model.name || model.id || 'Unknown Model'
      }));
    },
    enabled: !!providerId // 只有当 providerId 存在时才执行查询
  });
};

export const useProviderAndModelOptions = (selectedProvider) => {
  const { data: providersData = [], refetch: fetchProviders } = useProviders();
  const { data: modelsData = [], isLoading: modelsLoading } = useModelsByProvider(selectedProvider);
  
  return {
    providerOptions: providersData,
    modelOptions: [], // 保持为空，因为我们使用 filteredModelOptions
    filteredModelOptions: modelsData,
    modelsLoading,
    fetchProviderAndModelOptions: fetchProviders
  }
};;