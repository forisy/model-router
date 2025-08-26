import { getAccessToken, refreshAccessToken, logout } from './auth';

// API 基础 URL
const API_BASE_URL = '';

// 创建一个 API 客户端
class ApiClient {
  constructor() {
    this.baseURL = API_BASE_URL;
  }

  // 通用请求方法
  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const accessToken = getAccessToken();
    
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    // 添加认证头
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }

    try {
      let response = await fetch(url, config);
      
      // 如果是 401 错误，尝试刷新令牌
      // 但要避免在刷新令牌请求本身失败时再次尝试刷新
      if (response.status === 401 && accessToken && !options._isRetry) {
        const refreshed = await refreshAccessToken();
        if (refreshed) {
          // 使用新令牌重新请求
          config.headers.Authorization = `Bearer ${getAccessToken()}`;
          response = await fetch(url, { ...config, _isRetry: true });
        } else {
          // 刷新失败，清除本地存储并返回错误
          logout();
          throw new Error('Authentication failed');
        }
      }
      
      return response;
    } catch (error) {
      console.error('API 请求失败:', error);
      throw error;
    }
  }

  // GET 请求
  async get(endpoint, options = {}) {
    return this.request(endpoint, { method: 'GET', ...options });
  }

  // POST 请求
  async post(endpoint, data, options = {}) {
    return this.request(endpoint, {
      method: 'POST',
      body: JSON.stringify(data),
      ...options,
    });
  }

  // PUT 请求
  async put(endpoint, data, options = {}) {
    return this.request(endpoint, {
      method: 'PUT',
      body: JSON.stringify(data),
      ...options,
    });
  }

  // DELETE 请求
  async delete(endpoint, options = {}) {
    return this.request(endpoint, { method: 'DELETE', ...options });
  }
}

// 创建并导出 API 客户端实例
export const apiClient = new ApiClient();

// 封装一些常用的 API 调用
export const api = {
  post: apiClient.post.bind(apiClient),
  get: apiClient.get.bind(apiClient),
  put: apiClient.put.bind(apiClient),
  delete: apiClient.delete.bind(apiClient),
  
  // 认证相关
  login: (data) => apiClient.post('/api/admin/auth/login', data),
  register: (data) => apiClient.post('/api/admin/auth/register', data),
  getCurrentUser: () => apiClient.get('/api/admin/auth/me'),
  updateProfile: (data) => apiClient.put('/api/admin/auth/profile', data),
  changePassword: (data) => apiClient.post('/api/admin/auth/change-password', data),
  refresh: (data) => apiClient.post('/api/admin/auth/refresh', data),
  
  // API Key 相关
  getApiKeyPools: () => apiClient.get('/api/admin/api_key_pools'),
  createApiKeyPools: (data) => apiClient.post('/api/admin/api_key_pools', data),
  updateApiKeyPools: (id, data) => apiClient.put(`/api/admin/api_key_pools/${id}`, data),
  deleteApiKeyPools: (id) => apiClient.delete(`/api/admin/api_key_pools/${id}`),
  
  // 访问 API Key 相关
  getApiKeys: () => apiClient.get('/api/admin/api-keys'),
  createApiKey: (data) => apiClient.post('/api/admin/api-keys', data),
  updateApiKey: (id, data) => apiClient.put(`/api/admin/api-keys/${id}`, data),
  deleteApiKey: (id) => apiClient.delete(`/api/admin/api-keys/${id}`),
  
  // 提供商相关
  getProviders: () => apiClient.get('/api/admin/providers'),
  getProvider: (id) => apiClient.get(`/api/admin/providers/${id}`),
  createProvider: (data) => apiClient.post('/api/admin/providers', data),
  updateProvider: (id, data) => apiClient.put(`/api/admin/providers/${id}`, data),
  deleteProvider: (id) => apiClient.delete(`/api/admin/providers/${id}`),
  
  // 模型相关
  getModels: (params) => {
    const searchParams = new URLSearchParams(params);
    return apiClient.get(`/api/admin/models?${searchParams.toString()}`);
  },
  getModelsByProvider: (provider) => apiClient.get(`/api/admin/models?provider=${provider}`),
  getModel: (id) => apiClient.get(`/api/admin/models/${id}`),
  createModel: (data) => apiClient.post('/api/admin/models', data),
  updateModel: (id, data) => apiClient.put(`/api/admin/models/${id}`, data),
  deleteModel: (id) => apiClient.delete(`/api/admin/models/${id}`),
  toggleModel: (id, data) => apiClient.post(`/api/admin/models/${id}/toggle`, data),
  batchToggleModels: (data) => apiClient.post('/api/admin/models/batch-toggle', data),
  
  // 虚拟模型相关
  getVirtualModels: (params) => {
    const searchParams = new URLSearchParams(params);
    const queryString = searchParams.toString();
    return apiClient.get(`/api/admin/virtual-models${queryString ? `?${queryString}` : ''}`);
  },
  getVirtualModel: (id) => apiClient.get(`/api/admin/virtual-models/${id}`),
  createVirtualModel: (data) => apiClient.post('/api/admin/virtual-models', data),
  updateVirtualModel: (id, data) => apiClient.put(`/api/admin/virtual-models/${id}`, data),
  deleteVirtualModel: (id) => apiClient.delete(`/api/admin/virtual-models/${id}`),
  toggleVirtualModel: (id, data) => apiClient.post(`/api/admin/virtual-models/${id}/toggle`, data),
  selectVirtualModel: (id) => apiClient.post(`/api/admin/virtual-models/${id}/select`),
  
  // 模型指标相关
  updateModelMetrics: (modelId, data) => apiClient.put(`/api/admin/models/${modelId}/metrics`, data),
  
  // 定价相关
  getPricing: () => apiClient.get('/api/admin/pricing'),
  createPricing: (data) => apiClient.post('/api/admin/pricing', data),
  updatePricing: (id, data) => apiClient.put(`/api/admin/pricing/${id}`, data),
  updatePricingConfig: (data) => apiClient.put('/api/admin/pricing', data),
  deletePricing: (id) => apiClient.delete(`/api/admin/pricing/${id}`),
  deleteProviderPricing: (providerId) => apiClient.delete(`/api/admin/pricing/providers/${providerId}`),
  calculatePricing: (data) => apiClient.post('/api/admin/pricing/calculate', data),
  
  // 使用情况相关
  getUsage: (params) => {
    const searchParams = new URLSearchParams(params);
    return apiClient.get(`/api/admin/usage?${searchParams.toString()}`);
  },
  getUsageSummary: (params) => {
    const searchParams = new URLSearchParams(params);
    return apiClient.get(`/api/admin/usage/summary?${searchParams.toString()}`);
  },
  
  // 系统信息
  getSystemInfo: () => apiClient.get('/api/admin/system_info'),
  
  // 模型同步
  syncModels: () => apiClient.post('/api/admin/sync-models'),
  syncProviderModels: (providerId) => apiClient.post(`/api/admin/sync-models/${providerId}`),
};