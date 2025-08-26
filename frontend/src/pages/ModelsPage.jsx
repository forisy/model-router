import React, { useState, useMemo } from 'react';
import { Form, Input, Button, Select, App, Dropdown, Modal, Tabs, Badge } from 'antd';
import { DownOutlined, PlusOutlined } from '@ant-design/icons';
import ModelsTable from '../components/admin/Models/ModelsTable';
import ModelModal from '../components/admin/Models/ModelModal';
import ModelMetricsManagement from '../components/admin/Models/ModelMetricsManagement';
import { 
  useModels, 
  useCreateModel, 
  useUpdateModel, 
  useDeleteModel, 
  useToggleModel,
  useBatchToggleModels
} from '../components/admin/Models/useModels';
import { useProviders } from '../components/admin/ApiKeys/useApiKeyPools';
import PageContainer from '../components/admin/PageContainer';

const ModelsPage = () => {
  const { message } = App.useApp();
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [editingModel, setEditingModel] = useState(null);
  const [searchText, setSearchText] = useState('');
  const [selectedProvider, setSelectedProvider] = useState('');
  const [selectedRowKeys, setSelectedRowKeys] = useState([]);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [activeTab, setActiveTab] = useState('models'); // 'models' or 'metrics'
  const [form] = Form.useForm();
  
  // 构造查询参数，只在有值时传递
  const queryParams = useMemo(() => {
    const params = {
      page: currentPage,
      per_page: pageSize
    };
    if (searchText) params.search = searchText;
    if (selectedProvider) params.provider = selectedProvider;
    return params;
  }, [searchText, selectedProvider, currentPage, pageSize]);
  
  const { data: modelsResponse = { data: [], pagination: null }, isLoading, error, refetch } = useModels(queryParams);
  const models = modelsResponse.data || [];
  const pagination = modelsResponse.pagination;
  const { data: providersList = [], isLoading: providersLoading } = useProviders();
  
  // 使用新的 mutation hooks
  const { mutate: createModel } = useCreateModel(message);
  const { mutate: updateModel } = useUpdateModel(message);
  const { mutate: deleteModel } = useDeleteModel(message);
  const { mutate: toggleModel } = useToggleModel(message);
  const { mutate: batchToggleModels } = useBatchToggleModels(message);

  // 提取所有唯一提供商名称
  const uniqueProviders = useMemo(() => {
    if (!providersList || !Array.isArray(providersList)) return [];
    return providersList.map(provider => ({
      value: provider.id,
      label: provider.name || provider.id
    }));
  }, [providersList]);

  const handleAdd = () => {
    setEditingModel(null);
    form.resetFields();
    setIsModalVisible(true);
  };

  const handleEdit = (record) => {
    setEditingModel(record);
    form.setFieldsValue({
      id: record.id || '',
      name: record.name || '',
      provider: record.provider || '',
      type: record.type || '',
      max_tokens: record.max_tokens || undefined,
      temperature: record.temperature || undefined,
      top_p: record.top_p || undefined,
      stream: record.stream || false,
    });
    setIsModalVisible(true);
  };

  const handleDelete = async (modelId) => {
    deleteModel(modelId, {
      onSuccess: () => {
        // Refresh the models list
        refetch();
      }
    });
  };

  const handleToggleEnabled = async (modelId, enabled) => {
    toggleModel({ id: modelId, enabled }, {
      onSuccess: () => {
        // Refresh the models list
        refetch();
      }
    });
  };

  const handleBatchToggle = async (enabled) => {
    if (selectedRowKeys.length === 0) {
      message.warning('请先选择要操作的模型');
      return;
    }

    Modal.confirm({
      title: `确认${enabled ? '启用' : '禁用'}模型`,
      content: `确定要${enabled ? '启用' : '禁用'}选中的 ${selectedRowKeys.length} 个模型吗？`,
      onOk: () => {
        batchToggleModels({ modelIds: selectedRowKeys, enabled }, {
          onSuccess: () => {
            // 清空选择
            setSelectedRowKeys([]);
            // Refresh the models list
            refetch();
          }
        });
      }
    });
  };

  // 处理分页变化
  const handlePageChange = (page, size) => {
    setCurrentPage(page);
    setPageSize(size);
    setSelectedRowKeys([]); // 清空选中项
  };

  const handleOk = async () => {
    try {
      const values = await form.validateFields();
      
      if (editingModel) {
        // 更新模型
        updateModel({ id: editingModel.id, data: values }, {
          onSuccess: () => {
            setIsModalVisible(false);
          }
        });
      } else {
        // 创建模型
        createModel(values, {
          onSuccess: () => {
            setIsModalVisible(false);
          }
        });
      }
    } catch (error) {
      message.error(`操作失败: ${error.message}`);
      console.error('操作失败:', error);
    }
  };

  const handleCancel = () => {
    setIsModalVisible(false);
  };

  const handleProviderChange = (value) => {
    setSelectedProvider(value);
    setCurrentPage(1); // 重置到第一页
  };

  const clearFilters = () => {
    setSearchText('');
    setSelectedProvider('');
    setCurrentPage(1); // 重置到第一页
  };

  // 批量操作菜单
  const batchMenuItems = [
    {
      key: 'enable',
      label: '批量启用',
      onClick: () => handleBatchToggle(true)
    },
    {
      key: 'disable',
      label: '批量禁用',
      onClick: () => handleBatchToggle(false)
    }
  ];

  const tabItems = [
    {
      key: 'models',
      label: '模型管理',
      children: (
        <>
          <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', gap: 16, flex: 1 }}>
              <Input.Search
                placeholder="搜索模型 (ID, 名称, 提供商)"
                allowClear
                enterButton="搜索"
                onSearch={(value) => {
                  setSearchText(value);
                  setCurrentPage(1); // 重置到第一页
                }}
                onChange={(e) => {
                  setSearchText(e.target.value);
                  setCurrentPage(1); // 重置到第一页
                }}
                value={searchText}
                style={{ width: 300 }}
              />
              <Select
                placeholder="选择提供商"
                allowClear
                value={selectedProvider || undefined}
                onChange={handleProviderChange}
                style={{ width: 200 }}
                options={uniqueProviders}
              />
              <Button onClick={clearFilters}>
                清除筛选
              </Button>
            </div>
          </div>
          
          <ModelsTable 
            models={models}
            loading={isLoading}
            onEdit={handleEdit}
            onDelete={handleDelete}
            onToggleEnabled={handleToggleEnabled}
            selectedRowKeys={selectedRowKeys}
            onSelectionChange={setSelectedRowKeys}
            pagination={{
              current: currentPage,
              pageSize: pageSize,
              total: pagination?.total || 0,
              showSizeChanger: true,
              showQuickJumper: true,
              showTotal: (total, range) => `第 ${range[0]}-${range[1]} 条，共 ${total} 条`,
              onChange: handlePageChange,
              onShowSizeChange: handlePageChange,
              pageSizeOptions: ['10', '20', '50', '100']
            }}
          />

          <ModelModal
            visible={isModalVisible}
            form={form}
            providersList={providersList}
            editingModel={editingModel}
            onOk={handleOk}
            onCancel={handleCancel}
          />
        </>
      )
    },
    {
      key: 'metrics',
      label: (
        <span>
          模型指标管理 <Badge count={models.length} />
        </span>
      ),
      children: <ModelMetricsManagement />
    }
  ];

  return (
    <PageContainer 
      title="模型配置"
      extra={
        <div style={{ display: 'flex', gap: 8 }}>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
            添加模型
          </Button>
          <Dropdown menu={{ items: batchMenuItems }} disabled={selectedRowKeys.length === 0}>
            <Button>
              批量操作 <DownOutlined />
            </Button>
          </Dropdown>
        </div>
      }
    >
      <Tabs activeKey={activeTab} onChange={setActiveTab} items={tabItems} />
    </PageContainer>
  );
};

export default ModelsPage;