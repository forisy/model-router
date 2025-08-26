import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';
import { message } from 'antd';

// 特定提供商模型同步相关的自定义 Hook
export const useProviderModelSync = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (providerId) => {
      const response = await api.syncProviderModels(providerId);
      if (!response.ok) {
        let errorMessage = `提供商 ${providerId} 的模型同步失败`;
        try {
          const errorData = await response.json();
          errorMessage = errorData.message || errorData.error || errorMessage;
        } catch (error) {
          // 如果解析 JSON 失败，使用状态文本或默认消息
          errorMessage = response.statusText || errorMessage;
        }
        throw new Error(errorMessage);
      }
      return response.json();
    },
    onSuccess: (data) => {
      message.success(data.message || '提供商模型同步成功！');
      // 使相关查询失效，触发重新获取
      queryClient.invalidateQueries({ queryKey: ['models'] });
      queryClient.invalidateQueries({ queryKey: ['providers'] });
    },
    onError: (error) => {
      console.error("提供商模型同步失败:", error);
      message.error(`提供商模型同步失败: ${error.message || '未知错误'}`);
    },
  });
}