import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';
import { message } from 'antd';

// 模型同步相关的自定义 Hook
export const useModelSync = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async () => {
      const response = await api.syncModels();
      if (!response.ok) {
        let errorMessage = '模型同步失败';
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
      message.success(data.message || '模型同步成功！');
      // 使相关查询失效，触发重新获取
      queryClient.invalidateQueries({ queryKey: ['models'] });
      queryClient.invalidateQueries({ queryKey: ['providers'] });
    },
    onError: (error) => {
      console.error("模型同步失败:", error);
      message.error(`模型同步失败: ${error.message || '未知错误'}`);
    },
  });
};