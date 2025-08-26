import { useState, useEffect } from 'react';
import dayjs from 'dayjs';
import { api } from '../../../utils/apiClient';

export const useUsageData = () => {
  const [usageRecords, setUsageRecords] = useState([]);
  const [usageSummary, setUsageSummary] = useState({});
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    dateRange: [dayjs().subtract(7, 'day'), dayjs()],
    model: undefined,
    provider: undefined
  });
  const [models, setModels] = useState([]);
  const [providers, setProviders] = useState([]);
  // 添加分页状态
  const [pagination, setPagination] = useState({
    current: 1,
    pageSize: 20,
    total: 0
  });

  // 获取用量记录
  const fetchUsageRecords = async (page = pagination.current, pageSize = pagination.pageSize) => {
    setLoading(true);
    try {
      // 构造查询参数
      const params = {};
      
      // 添加分页参数
      params.page = page;
      params.per_page = pageSize;
      
      // 添加日期范围参数
      if (filters.dateRange && filters.dateRange.length === 2) {
        params.start_date = filters.dateRange[0].format('YYYY-MM-DD');
        params.end_date = filters.dateRange[1].format('YYYY-MM-DD');
      }
      
      // 添加模型筛选参数
      if (filters.model) {
        params.model_name = filters.model;
      }
      
      // 添加提供商筛选参数
      if (filters.provider) {
        params.provider_id = filters.provider;
      }
      
      const response = await api.getUsage(params);
      if (!response.ok) {
        throw new Error('Failed to fetch usage data');
      }
      const data = await response.json();
      
      // 处理API响应
      const records = data.data || [];
      if (records.length > 0) {
        // 处理数据格式
        const processedRecords = records.map(record => ({
          ...record,
          timestamp: new Date(record.timestamp + 'Z').toLocaleString(),
          cost: parseFloat(record.cost).toFixed(6)
        }));
        setUsageRecords(processedRecords);
      } else {
        setUsageRecords([]);
      }
      
      // 更新分页信息
      if (data.pagination) {
        setPagination(prev => ({
          ...prev,
          current: data.pagination.page || page,
          pageSize: data.pagination.per_page || pageSize,
          total: data.pagination.total || 0
        }));
      }
    } catch (error) {
      console.error('获取用量记录失败:', error);
    } finally {
      setLoading(false);
    }
  };

  // 获取用量统计摘要
  const fetchUsageSummary = async () => {
    try {
      // 构造查询参数
      const params = {};
      
      // 添加日期范围参数
      if (filters.dateRange && filters.dateRange.length === 2) {
        params.start_date = filters.dateRange[0].format('YYYY-MM-DD');
        params.end_date = filters.dateRange[1].format('YYYY-MM-DD');
      }
      
      // 添加模型筛选参数
      if (filters.model) {
        params.model_name = filters.model;
      }
      
      // 添加提供商筛选参数
      if (filters.provider) {
        params.provider_id = filters.provider;
      }
      
      const response = await api.getUsageSummary(params);
      if (!response.ok) {
        throw new Error('Failed to fetch usage summary');
      }
      const data = await response.json();
      setUsageSummary(data);
    } catch (error) {
      console.error('获取用量统计摘要失败:', error);
    }
  };

  // 获取提供商列表
  const fetchProviders = async () => {
    try {
      // 获取提供商列表
      const response = await api.getProviders();
      if (!response.ok) {
        throw new Error('Failed to fetch providers');
      }
      const providersData = await response.json();
      if (providersData) {
        const providers = providersData.map(provider => provider);
        setProviders(providers);
      }
    } catch (error) {
      console.error('获取提供商列表失败:', error);
    }
  };

  // 获取模型列表
  const fetchModels = async (providerId, searchQuery = '') => {
    try {
      const params = {
        include_disabled: 'true',
        include_virtual: 'true'
      };
      
      // 添加提供商筛选
      if (providerId) {
        params.provider = providerId;
      }
      
      // 添加搜索查询
      if (searchQuery) {
        params.search = searchQuery;
        params.per_page = 100; // 增加每页数量以提供更多搜索结果
      }
      
      const response = await api.getModels(params);
      if (!response.ok) {
        console.error('Failed to fetch models, status:', response.status);
        setModels([]); // 确保设置一个默认值
        return;
      }
      const modelsData = await response.json();
      
      if (modelsData) {
        const modelsList = modelsData.data && Array.isArray(modelsData.data) ? modelsData.data : 
                          Array.isArray(modelsData) ? modelsData : [];
        
        const modelNames = [...new Set(modelsList.map(model => model.id))];
        setModels(modelNames);
        
        // 如果当前选择的模型不在新列表中，则清除模型筛选条件
        if (filters.model && !modelNames.includes(filters.model)) {
          setFilters(prev => ({ ...prev, model: undefined }));
        }
      } else {
        setModels([]); // 确保设置一个默认值
      }
    } catch (error) {
      console.error('获取模型列表失败:', error);
      setModels([]); // 确保设置一个默认值
    }
  };

  // 搜索模型
  const searchModels = async (searchQuery) => {
    if (!searchQuery) {
      // 如果搜索查询为空，获取所有模型
      await fetchModels(filters.provider);
      return;
    }
    
    // 执行搜索
    await fetchModels(filters.provider, searchQuery);
  };

  // 获取筛选选项（模型和提供商列表）
  const fetchFilterOptions = async () => {
    await fetchProviders();
    await fetchModels(filters.provider);
  };

  // 当提供商筛选条件改变时，更新模型列表
  useEffect(() => {
    fetchModels(filters.provider);
  }, [filters.provider]);

  // 应用筛选
  const applyFilters = () => {
    // 重置分页到第一页
    setPagination(prev => ({ ...prev, current: 1 }));
    fetchUsageRecords(1, pagination.pageSize);
    fetchUsageSummary();
  };

  // 处理分页变化
  const handlePaginationChange = (page, pageSize) => {
    setPagination(prev => ({ ...prev, current: page, pageSize }));
    fetchUsageRecords(page, pageSize);
  };

  // 重置筛选
  const resetFilters = () => {
    setFilters({
      dateRange: [dayjs().subtract(7, 'day'), dayjs()],
      model: undefined,
      provider: undefined
    });
    // 重置分页
    setPagination(prev => ({ ...prev, current: 1 }));
  };

  // 初始化数据
  useEffect(() => {
    fetchFilterOptions();
    applyFilters();
  }, []);

  // 刷新所有数据
  const refreshData = () => {
    fetchFilterOptions();
    fetchUsageRecords();
    fetchUsageSummary();
  };

  return {
    usageRecords,
    usageSummary,
    loading,
    filters,
    setFilters,
    models,
    providers,
    pagination,
    fetchUsageRecords,
    fetchUsageSummary,
    applyFilters,
    resetFilters,
    refreshData,
    handlePaginationChange,
    searchModels
  };
};