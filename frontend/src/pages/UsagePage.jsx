import React from 'react';
import { Card, message } from 'antd';
import FilterSection from '../components/admin/Usage/FilterSection';
import SummarySection from '../components/admin/Usage/SummarySection';
import ChartsSection from '../components/admin/Usage/ChartsSection';
import UsageTable from '../components/admin/Usage/UsageTable';
import { useUsageData } from '../components/admin/Usage/useUsageData';
import { api } from '../utils/apiClient';

const UsagePage = () => {
  const {
    usageRecords,
    usageSummary,
    loading,
    filters,
    setFilters,
    models,
    providers,
    pagination,
    applyFilters,
    resetFilters,
    refreshData,
    handlePaginationChange,
    searchModels
  } = useUsageData();

  // 导出数据
  const exportData = () => {
    // 创建CSV内容
    const headers = [
      'ID', '模型名称', '提供商', '模式', '提示词Token', '完成Token', '缓存Token', '音频Token', '推理Token', '总Token', '成本', '时间'
    ];
    
    const csvContent = [
      headers.join(','),
      ...usageRecords.map(record => [
        record.id,
        record.model_name,
        record.provider_id,
        record.mode || 'standard',
        record.prompt_tokens,
        record.completion_tokens,
        record.cached_tokens || 0,
        record.audio_tokens || 0,
        record.reasoning_tokens || 0,
        record.total_tokens,
        record.cost,
        record.timestamp
      ].join(','))
    ].join('\n');
    
    // 创建下载链接
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute('download', `usage_records_${new Date().toISOString().slice(0, 10)}.csv`);
    link.click();
  };

  // 清空所有数据
  const clearAllData = async () => {
    try {
      const response = await api.delete('/api/admin/usage');
      
      if (response.ok) {
        const result = await response.json();
        message.success(result.message);
        // 刷新数据
        refreshData();
      } else {
        const error = await response.json();
        message.error(error.error || '清空数据失败');
      }
    } catch (error) {
      console.error('清空数据时发生错误:', error);
      message.error('清空数据时发生错误');
    }
  };

  return (
    <div style={{ padding: '20px' }}>
      <h1>用量统计</h1>
      
      <FilterSection
        filters={filters}
        setFilters={setFilters}
        models={models}
        providers={providers}
        applyFilters={applyFilters}
        resetFilters={resetFilters}
        exportData={exportData}
        clearAllData={clearAllData}
        searchModels={searchModels}
      />
      
      <SummarySection usageSummary={usageSummary} />
      
      <ChartsSection usageSummary={usageSummary} />
      
      <UsageTable 
        usageRecords={usageRecords} 
        loading={loading} 
        pagination={pagination}
        onPaginationChange={handlePaginationChange}
      />
    </div>
  );
};

export default UsagePage;