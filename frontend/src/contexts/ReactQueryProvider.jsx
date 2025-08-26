import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';

// 创建 QueryClient 实例
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // 查询失败时重试次数
      retry: 1,
      // 禁用缓存数据的后台刷新
      refetchOnWindowFocus: false,
      // 数据保持活跃的时间
      staleTime: 1000 * 60 * 5, // 5分钟
      // 缓存数据保留时间
      cacheTime: 1000 * 60 * 30, // 30分钟
    },
  },
});

// React Query Provider 组件
export const ReactQueryProvider = ({ children }) => {
  return (
    <QueryClientProvider client={queryClient}>
      {children}
      {/* 开发工具，仅在开发环境中显示 */}
      {import.meta.env.DEV && <ReactQueryDevtools initialIsOpen={false} />}
    </QueryClientProvider>
  );
};