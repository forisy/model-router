import { apiClient } from './apiClient';

// 存储令牌的键名
const ACCESS_TOKEN_KEY = 'access_token';
const REFRESH_TOKEN_KEY = 'refresh_token';
const USER_INFO_KEY = 'user_info';

/**
 * 登录函数
 * @param {string} username - 用户名
 * @param {string} password - 密码
 * @returns {Promise<Object>} 登录结果
 */
export async function login(username, password) {
  try {
    const response = await apiClient.post('/api/admin/auth/login', { username, password });
    
    if (!response.ok) {
      const errorData = await response.json();
      return { success: false, error: errorData.error || '登录失败' };
    }

    const data = await response.json();

    // 存储令牌和用户信息
    localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, data.refresh_token);
    if (data.user) {
      localStorage.setItem(USER_INFO_KEY, JSON.stringify(data.user));
    }
    return { success: true, user: data.user };
  } catch (error) {
    console.error('登录请求失败:', error);
    return { success: false, error: '网络错误，请稍后重试' };
  }
}

/**
 * 注册函数
 * @param {string} username - 用户名
 * @param {string} email - 邮箱
 * @param {string} password - 密码
 * @returns {Promise<Object>} 注册结果
 */
export async function register(username, email, password) {
  try {
    const response = await apiClient.post('/api/admin/auth/register', { username, email, password });

    if (!response.ok) {
      const errorData = await response.json();
      return { success: false, error: errorData.error || '注册失败' };
    }

    const data = await response.json();

    // 存储令牌和用户信息
    localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, data.refresh_token);
    if (data.user) {
      localStorage.setItem(USER_INFO_KEY, JSON.stringify(data.user));
    }
    return { success: true, user: data.user };
  } catch (error) {
    console.error('注册请求失败:', error);
    return { success: false, error: '网络错误，请稍后重试' };
  }
}

/**
 * 登出函数
 */
export function logout() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_INFO_KEY);
}

/**
 * 获取访问令牌
 * @returns {string|null} 访问令牌
 */
export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

/**
 * 获取刷新令牌
 * @returns {string|null} 刷新令牌
 */
export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

/**
 * 获取用户信息
 * @returns {Object|null} 用户信息
 */
export function getUserInfo() {
  const userInfo = localStorage.getItem(USER_INFO_KEY);
  return userInfo ? JSON.parse(userInfo) : null;
}

/**
 * 刷新访问令牌
 * @returns {Promise&lt;boolean&gt;} 刷新结果
 */
export async function refreshAccessToken() {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    return false;
  }

  try {
    // 直接使用 fetch 而不是 apiClient 来避免循环重试
    const response = await fetch('/api/admin/auth/refresh', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ refresh_token: refreshToken })
    });

    if (!response.ok) {
      // 刷新令牌失效，需要重新登录
      logout();
      return false;
    }

    const data = await response.json();
    localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);
    return true;
  } catch (error) {
    console.error('刷新令牌失败:', error);
    return false;
  }
}

/**
 * 获取当前用户信息
 * @returns {Promise<Object>} 用户信息
 */
export async function getCurrentUser() {
  let accessToken = getAccessToken();
  if (!accessToken) {
    return null;
  }

  try {
    let response = await apiClient.get('/api/admin/auth/me');

    // 如果令牌过期，尝试刷新
    if (response.status === 401) {
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        response = await apiClient.get('/api/admin/auth/me');
      } else {
        return null;
      }
    }

    if (!response.ok) {
      // 如果是其他错误状态码，也返回null
      return null;
    }

    const data = await response.json();

    // 更新存储的用户信息
    if (data && data.user) {
      localStorage.setItem(USER_INFO_KEY, JSON.stringify(data.user));
      return data.user;
    }
    
    return null;
  } catch (error) {
    console.error('获取用户信息失败:', error);
    return null;
  }
}

/**
 * 更新用户信息
 * @param {Object} userData - 要更新的用户数据
 * @returns {Promise&lt;Object&gt;} 更新结果
 */
export async function updateUserInfo(userData) {
  let accessToken = getAccessToken();
  if (!accessToken) {
    return { success: false, error: '未登录' };
  }

  try {
    let response = await apiClient.put('/api/admin/auth/profile', userData);

    // 如果令牌过期，尝试刷新
    if (response.status === 401) {
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        response = await apiClient.put('/api/admin/auth/profile', userData);
      }
    }

    if (!response.ok) {
      const errorData = await response.json();
      return { success: false, error: errorData.error || '更新失败' };
    }

    const data = await response.json();

    // 更新存储的用户信息
    localStorage.setItem(USER_INFO_KEY, JSON.stringify(data.user));
    return { success: true, user: data.user };
  } catch (error) {
    console.error('更新用户信息失败:', error);
    return { success: false, error: '网络错误，请稍后重试' };
  }
}

/**
 * 修改密码
 * @param {string} oldPassword - 旧密码
 * @param {string} newPassword - 新密码
 * @returns {Promise&lt;Object&gt;} 修改结果
 */
export async function changePassword(oldPassword, newPassword) {
  let accessToken = getAccessToken();
  if (!accessToken) {
    return { success: false, error: '未登录' };
  }

  try {
    let response = await apiClient.post('/api/admin/auth/change-password', { 
      old_password: oldPassword, 
      new_password: newPassword 
    });

    // 如果令牌过期，尝试刷新
    if (response.status === 401) {
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        response = await apiClient.post('/api/admin/auth/change-password', { 
          old_password: oldPassword, 
          new_password: newPassword 
        });
      }
    }

    if (!response.ok) {
      const errorData = await response.json();
      return { success: false, error: errorData.error || '修改失败' };
    }

    const data = await response.json();
    return { success: true, message: data.message || '密码修改成功' };
  } catch (error) {
    console.error('修改密码失败:', error);
    return { success: false, error: '网络错误，请稍后重试' };
  }
}

/**
 * 检查是否已登录
 * @returns {boolean} 是否已登录
 */
export function isAuthenticated() {
  const accessToken = getAccessToken();
  const userInfo = getUserInfo();
  return !!accessToken && !!userInfo;
}