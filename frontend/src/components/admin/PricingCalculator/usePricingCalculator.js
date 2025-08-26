import { useQuery, useMutation } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';
import { message } from 'antd';

// Pricing Calculator 相关的自定义 Hooks
export const usePricingCalculator = () => {
  // 获取提供商列表
  const { data: providers = [], isLoading: isProvidersLoading, refetch: fetchProvidersList } = useQuery({
    queryKey: ['providers'],
    queryFn: async () => {
      const response = await api.getProviders();
      if (!response.ok) {
        throw new Error('Failed to fetch providers');
      }
      const providersData = await response.json();
      // 确保每个提供商都有必要的字段
      return providersData.map(provider => ({
        ...provider,
        enabled: provider.enabled !== undefined ? provider.enabled : true,
        api_base: provider.api_base || '',
        models_url: provider.models_url || '',
        method: provider.method || 'POST',
        timeout: provider.timeout !== undefined ? provider.timeout : 30,
      }));
    },
  });

  // 根据提供商获取模型列表 (返回查询配置而不是直接调用 useQuery)
  const getModelsByProvider = (providerId) => {
    return {
      queryKey: ['models', providerId],
      queryFn: async () => {
        const response = await api.getModels({ provider: providerId });
        if (!response.ok) {
          throw new Error('Failed to fetch models');
        }
        const result = await response.json();
        
        // 确保返回的数据结构正确
        if (!result || typeof result !== 'object') {
          return [];
        }
        
        // 如果数据是对象且包含data字段，返回data字段
        if (result.data && Array.isArray(result.data)) {
          // 确保每个模型都有必要的字段
          return result.data.map(model => ({
            ...model,
            enabled: model.enabled !== undefined ? model.enabled : true,
            deleted: model.deleted !== undefined ? model.deleted : false,
            stream: model.stream !== undefined ? model.stream : false,
          }));
        }
        
        // 如果数据本身就是数组，直接返回
        if (Array.isArray(result)) {
          // 确保每个模型都有必要的字段
          return result.map(model => ({
            ...model,
            enabled: model.enabled !== undefined ? model.enabled : true,
            deleted: model.deleted !== undefined ? model.deleted : false,
            stream: model.stream !== undefined ? model.stream : false,
          }));
        }
        
        // 其他情况返回空数组
        return [];
      },
      enabled: !!providerId,
    };
  };

  // 计算定价
  const { mutateAsync: calculateCost, isLoading: isCalculating } = useMutation({
    mutationFn: async (data) => {
      // 构建token_usage对象，包含所有可能的token类型
      const token_usage = {};
      
      // 处理标准token类型，确保只添加有效的数字值
      if (data.promptTokens !== undefined && data.promptTokens !== null && !isNaN(data.promptTokens)) 
        token_usage.prompt = Number(data.promptTokens);
      if (data.completionTokens !== undefined && data.completionTokens !== null && !isNaN(data.completionTokens)) 
        token_usage.completion = Number(data.completionTokens);
      if (data.cachedTokens !== undefined && data.cachedTokens !== null && !isNaN(data.cachedTokens)) 
        token_usage.cached = Number(data.cachedTokens);
      if (data.audioTokens !== undefined && data.audioTokens !== null && !isNaN(data.audioTokens)) 
        token_usage.audio = Number(data.audioTokens);
      if (data.imageCount !== undefined && data.imageCount !== null && !isNaN(data.imageCount)) 
        token_usage.image = Number(data.imageCount);
      
      // 处理自定义token类型，确保只添加有效的数字值
      Object.keys(data).forEach(key => {
        if (key.endsWith('Tokens') && !['promptTokens', 'completionTokens', 'cachedTokens', 'audioTokens'].includes(key)) {
          const value = data[key];
          if (value !== undefined && value !== null && !isNaN(value)) {
            const tokenType = key.replace('Tokens', '');
            token_usage[tokenType] = Number(value);
          }
        }
      });
      
      // 转换数据格式以匹配后端 API 期望的格式
      const transformedData = {
        provider_id: data.providerId,
        model_name: data.modelName,
        mode: data.mode,
        token_usage: token_usage
      };
      
      const response = await api.calculatePricing(transformedData);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to calculate pricing');
      }
      return response.json();
    },
    onSuccess: (data) => {
      console.log('定价计算成功:', data);
    },
    onError: (error) => {
      console.error("定价计算失败:", error);
      message.error(`定价计算失败: ${error.message}`);
    },
  });

  return {
    providers,
    isProvidersLoading,
    getModelsByProvider,
    calculateCost,
    isCalculating,
    fetchProvidersList
  };
};