import React, { createContext, useState, useContext, useEffect } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { isAuthenticated, getUserInfo, logout } from '../utils/auth';
import { api } from '../utils/apiClient';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const queryClient = useQueryClient();
  
  // 使用 React Query 管理用户状态
  const { data: user, isLoading, refetch } = useQuery({
    queryKey: ['user'],
    queryFn: async () => {
      // 确保总是返回一个值，即使为null
      // 检查本地存储中的认证信息
      const accessToken = localStorage.getItem('access_token');
      const userInfo = localStorage.getItem('user_info');
      
      // 如果没有访问令牌，直接返回null
      if (!accessToken) {
        return null;
      }
      
      try {
        // 如果本地存储中有用户信息，先使用它
        if (userInfo) {
          try {
            const parsedUserInfo = JSON.parse(userInfo);
            if (parsedUserInfo) {
              // 先返回本地存储的用户信息，然后在后台验证
              setTimeout(() => {
                // 触发后台验证
                refetch();
              }, 0);
              return parsedUserInfo;
            }
          } catch (e) {
            // JSON解析失败，继续正常流程
          }
        }
        
        // 获取最新的用户信息
        const response = await api.getCurrentUser();
        if (!response.ok) {
          throw new Error('Failed to fetch user');
        }
        const userData = await response.json();
        // 确保返回值不是undefined
        return userData.user || null;
      } catch (error) {
        // 如果获取用户信息失败，清除认证状态
        logout();
        return null;
      }
    },
    // 只有在初始加载时才自动运行
    enabled: true,
    // 不需要频繁刷新用户信息
    staleTime: 1000 * 60 * 5, // 5分钟
    // 缓存时间
    cacheTime: 1000 * 60 * 60 * 24, // 24小时
    // 确保在重新聚焦时不会重新获取
    refetchOnWindowFocus: false,
    // 确保在重新连接时不会重新获取
    refetchOnReconnect: false,
  });

  const login = (userData) => {
    // 更新用户数据
    queryClient.setQueryData(['user'], userData);
  };

  const handleLogout = () => {
    logout();
    // 清除用户查询缓存
    queryClient.setQueryData(['user'], null);
    // 清除所有查询缓存
    queryClient.clear();
  };

  const value = {
    user,
    login,
    logout: handleLogout,
    isAuthenticated: !!user,
    loading: isLoading,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
  return useContext(AuthContext);
};