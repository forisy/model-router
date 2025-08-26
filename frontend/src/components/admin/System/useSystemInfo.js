import { useQuery } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';

// System Info 相关的自定义 Hooks
export const useSystemInfo = (message) => {
  return useQuery({
    queryKey: ['systemInfo'],
    queryFn: async () => {
      const response = await api.getSystemInfo();
      if (!response.ok) {
        let errorMessage = `Failed to fetch system info: ${response.status} ${response.statusText}`;
        try {
          const errorData = await response.json();
          errorMessage = errorData.error || errorData.message || errorMessage;
        } catch (error) {
          // 忽略 JSON 解析错误，使用默认消息
        }
        message.error(`获取系统信息失败: ${errorMessage}`);
        throw new Error(errorMessage);
      }
      return response.json();
    },
    // 每5秒自动刷新一次数据
    refetchInterval: 5000,
    // 即使浏览器窗口不在焦点时也继续刷新
    refetchIntervalInBackground: true,
  });
};