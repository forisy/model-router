import React, { useState, useEffect } from 'react';
import { Table, Button, Modal, Form, Input, Select, Switch, Popconfirm, Space, message, Tag, Collapse } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, PlayCircleOutlined } from '@ant-design/icons';
import {
  useVirtualModels,
  useCreateVirtualModel,
  useUpdateVirtualModel,
  useDeleteVirtualModel,
  useToggleVirtualModel,
  useSelectVirtualModel
} from '../components/admin/Models/useVirtualModels';
import { useModels } from '../components/admin/Models/useModels';
import { useProviders } from '../components/admin/ApiKeys/useApiKeyPools';
import PageContainer from '../components/admin/PageContainer';

const { Option } = Select;
const { TextArea } = Input;
const { Panel } = Collapse;

const VirtualModelsPage = () => {
  const [modalVisible, setModalVisible] = useState(false);
  const [editingVirtualModel, setEditingVirtualModel] = useState(null);
  const [form] = Form.useForm();
  const [filterCriteria, setFilterCriteria] = useState({
    modelType: undefined,
    modelSize: undefined,
    specialFeatures: []
  });
  const [filteredModels, setFilteredModels] = useState([]);

  // 使用 React Query 获取虚拟模型和模型数据
  const { data: virtualModels = [], isLoading: virtualModelsLoading, refetch: refetchVirtualModels } = useVirtualModels();
  const { data: modelsData, isLoading: modelsLoading } = useModels({ include_disabled: 'true' });
  const models = modelsData?.data || [];
  const { data: providersList = [], isLoading: providersLoading } = useProviders();

  // 使用 React Query 的 mutation hooks
  const { mutate: createVirtualModel } = useCreateVirtualModel();
  const { mutate: updateVirtualModel } = useUpdateVirtualModel();
  const { mutate: deleteVirtualModel } = useDeleteVirtualModel();
  const { mutate: toggleVirtualModel } = useToggleVirtualModel();
  const { mutate: selectVirtualModel } = useSelectVirtualModel();

  // 根据筛选条件过滤模型
  useEffect(() => {
    console.log('Models updated:', models);
    console.log('Filter criteria updated:', filterCriteria);

    if (!models || models.length === 0) {
      setFilteredModels([]);
      return;
    }

    let result = [...models];
    console.log('Initial models count:', result.length);

    // 根据模型类型筛选
    if (filterCriteria.modelType) {
      result = result.filter(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        console.log(`Checking model ${model.id} type: ${capabilities.model_type} === ${filterCriteria.modelType}`);
        return capabilities.model_type === filterCriteria.modelType;
      });
      console.log('After type filter:', result.length);
    }

    // 根据模型大小筛选
    if (filterCriteria.modelSize) {
      result = result.filter(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        console.log(`Checking model ${model.id} size: ${capabilities.model_size} === ${filterCriteria.modelSize}`);
        return capabilities.model_size === filterCriteria.modelSize;
      });
      console.log('After size filter:', result.length);
    }

    // 根据特殊功能筛选
    if (filterCriteria.specialFeatures && filterCriteria.specialFeatures.length > 0) {
      result = result.filter(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        const specialFeatures = capabilities.special_features || [];
        console.log(`Checking model ${model.id} features:`, specialFeatures, 'includes all of', filterCriteria.specialFeatures);
        return filterCriteria.specialFeatures.every(feature => specialFeatures.includes(feature));
      });
      console.log('After features filter:', result.length);
    }

    setFilteredModels(result);
    console.log('Filtered models:', result);
  }, [models, filterCriteria]);

  const handleAdd = () => {
    setEditingVirtualModel(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (record) => {
    console.log('Editing record:', record);
    console.log('Record model_ids:', record.model_ids);
    console.log('Available models:', models);

    setEditingVirtualModel(record);
    form.setFieldsValue({
      id: record.id,
      name: record.name,
      description: record.description,
      model_ids: record.model_ids,
      enabled: record.enabled,
      strategy: record.strategy || 'round_robin'
    });
    setModalVisible(true);
  };

  const handleDelete = async (virtualModelId) => {
    deleteVirtualModel(virtualModelId, {
      onSuccess: () => {
        refetchVirtualModels();
      }
    });
  };

  const handleToggleEnabled = async (virtualModelId, enabled) => {
    toggleVirtualModel({ id: virtualModelId, enabled }, {
      onSuccess: () => {
        refetchVirtualModels();
      }
    });
  };

  // 测试路由功能
  const handleTestRoute = async (virtualModelId) => {
    selectVirtualModel(virtualModelId);
  };

  const handleOk = async () => {
    try {
      const values = await form.validateFields();

      // 如果是编辑模式且ID被修改，需要特殊处理
      if (editingVirtualModel && values.id !== editingVirtualModel.id) {
        message.error('不能修改虚拟模型ID');
        return;
      }

      if (editingVirtualModel) {
        // 更新虚拟模型
        updateVirtualModel({ id: editingVirtualModel.id, data: values }, {
          onSuccess: () => {
            setModalVisible(false);
            refetchVirtualModels();
          }
        });
      } else {
        // 创建虚拟模型
        createVirtualModel(values, {
          onSuccess: () => {
            setModalVisible(false);
            refetchVirtualModels();
          }
        });
      }
    } catch (error) {
      message.error(`操作失败: ${error.message}`);
      console.error('操作失败:', error);
    }
  };

  const handleCancel = () => {
    setModalVisible(false);
  };

  const handleFilterChange = (field, value) => {
    console.log(`Filter changed: ${field} = ${value}`);
    setFilterCriteria(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleSpecialFeaturesChange = (features) => {
    console.log(`Special features changed:`, features);
    setFilterCriteria(prev => ({
      ...prev,
      specialFeatures: features
    }));
  };

  const columns = [
    {
      title: '状态',
      dataIndex: 'enabled',
      key: 'enabled',
      render: (enabled, record) => (
        <Switch
          checked={enabled}
          onChange={(checked) => handleToggleEnabled(record.id, checked)}
        />
      ),
      width: 80,
      filters: [
        { text: '启用', value: true },
        { text: '禁用', value: false },
      ],
      onFilter: (value, record) => record.enabled === value,
    },
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      sorter: (a, b) => a.id.localeCompare(b.id),
      render: (id) => 'virtual/' + id,
    },
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      sorter: (a, b) => a.name.localeCompare(b.name),
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: '包含模型',
      dataIndex: 'model_ids',
      key: 'model_ids',
      render: (model_ids) => {
        if (!model_ids || model_ids.length === 0) return '';

        // 显示前3个模型，超出的显示数量
        const displayedModels = model_ids.slice(0, 3);
        const remainingCount = model_ids.length - 3;

        return (
          <div>
            {displayedModels.map((modelId, index) => {
              // 查找模型名称
              const model = models.find(m => m.id === modelId);
              const modelName = model ? (model.name || model.id) : modelId;

              return (
                <Tag
                  key={modelId}
                  color="blue"
                  style={{ marginRight: 4, marginBottom: 4 }}
                >
                  {modelName}
                </Tag>
              );
            })}
            {remainingCount > 0 && (
              <Tag
                color="blue"
                style={{ marginRight: 4, marginBottom: 4 }}
              >
                +{remainingCount} 更多
              </Tag>
            )}
          </div>
        );
      },
      ellipsis: true,
    },
    {
      title: '策略',
      dataIndex: 'strategy',
      key: 'strategy',
      render: (strategy) => {
        switch (strategy) {
          case 'round_robin':
            return '轮询';
          case 'random':
            return '随机';
          default:
            return strategy;
        }
      },
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
          <Button
            type="link"
            icon={<PlayCircleOutlined />}
            onClick={() => handleTestRoute(record.id)}
            title="测试路由"
          >
            测试
          </Button>
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          >
            编辑
          </Button>
          <Popconfirm
            title="确定删除吗?"
            onConfirm={() => handleDelete(record.id)}
            okText="是"
            cancelText="否"
          >
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const expandedRowRender = (record) => {
    if (!record.model_ids || record.model_ids.length === 0) return null;

    // 创建模型映射以便快速查找
    const modelMap = {};
    models.forEach(model => {
      modelMap[model.id] = model;
    });

    return (
      <div style={{ marginLeft: 60 }}>
        <h4>包含的模型列表:</h4>
        <div style={{ display: 'flex', flexWrap: 'wrap' }}>
          {record.model_ids.map(modelId => {
            const model = modelMap[modelId];
            const modelName = model ? (model.name || model.id) : modelId;
            const provider = providersList.find(p => p.id === (model ? model.provider : null));
            const isProviderEnabled = provider ? provider.enabled : false;
            const isModelDisabled = model && (model.deleted || !model.enabled || !isProviderEnabled);

            // 获取模型指标信息
            const metrics = model?.metrics || {};
            const capabilities = metrics.capabilities || {};
            const performance = metrics.performance || {};
            const specialFeatures = capabilities.special_features || [];

            return (
              <div key={modelId} style={{ marginRight: 8, marginBottom: 8, padding: '4px 8px', border: '1px solid #d9d9d9', borderRadius: 4 }}>
                <div>
                  <Tag
                    color={isModelDisabled ? "red" : "blue"}
                  >
                    {modelName}
                  </Tag>
                </div>
                {capabilities.model_type && (
                  <div style={{ fontSize: '12px', color: '#666' }}>
                    类型: {capabilities.model_type}
                  </div>
                )}
                {capabilities.model_size && (
                  <div style={{ fontSize: '12px', color: '#666' }}>
                    大小: {capabilities.model_size}
                  </div>
                )}
                {specialFeatures.length > 0 && (
                  <div style={{ fontSize: '12px', color: '#666' }}>
                    功能: {specialFeatures.join(', ')}
                  </div>
                )}
                {model && model.deleted && ' (已删除)'}
                {model && !model.enabled && !model.deleted && ' (已禁用)'}
                {model && model.enabled && !isProviderEnabled && !model.deleted && ' (提供商已禁用)'}
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  // 获取所有唯一的模型类型和特殊功能
  const getModelTypes = () => {
    if (!models || models.length === 0) return [];

    const types = new Set();
    models.forEach(model => {
      const metrics = model.metrics || {};
      const capabilities = metrics.capabilities || {};
      if (capabilities.model_type) {
        types.add(capabilities.model_type);
      }
    });
    return Array.from(types);
  };

  const getModelSizes = () => {
    if (!models || models.length === 0) return [];

    const sizes = new Set();
    models.forEach(model => {
      const metrics = model.metrics || {};
      const capabilities = metrics.capabilities || {};
      if (capabilities.model_size) {
        sizes.add(capabilities.model_size);
      }
    });
    return Array.from(sizes);
  };

  const getSpecialFeatures = () => {
    if (!models || models.length === 0) return [];

    const features = new Set();
    models.forEach(model => {
      const metrics = model.metrics || {};
      const capabilities = metrics.capabilities || {};
      const specialFeatures = capabilities.special_features || [];
      specialFeatures.forEach(feature => features.add(feature));
    });
    return Array.from(features);
  };

  return (
    <PageContainer
      title="虚拟模型分组"
      extra={
        <div style={{ display: 'flex', gap: 8 }}>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={handleAdd}
          >
            添加虚拟模型
          </Button>
        </div>
      }
    >
      <Table
        columns={columns}
        dataSource={virtualModels}
        rowKey="id"
        scroll={{ x: true }}
        size="small"
        bordered
        loading={virtualModelsLoading || modelsLoading}
        style={{ width: '100%' }}
        expandable={{
          expandedRowRender,
          rowExpandable: record => record.model_ids && record.model_ids.length > 3
        }}
      />

      <Modal
        title={editingVirtualModel ? '编辑虚拟模型' : '添加虚拟模型'}
        open={modalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        width={800}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="id"
            label="ID"
            rules={[{ required: true, message: '请输入虚拟模型ID!' }]}
          >
            <Input disabled={!!editingVirtualModel} />
          </Form.Item>

          <Form.Item
            name="name"
            label="名称"
            rules={[{ required: true, message: '请输入虚拟模型名称!' }]}
          >
            <Input />
          </Form.Item>

          <Form.Item
            name="description"
            label="描述"
          >
            <TextArea rows={3} />
          </Form.Item>

          <Collapse>
            <Panel header="模型筛选条件" key="1">
              <Form.Item
                label="模型类型"
              >
                <Select
                  placeholder="请选择模型类型"
                  value={filterCriteria.modelType}
                  onChange={(value) => handleFilterChange('modelType', value)}
                  allowClear
                >
                  {getModelTypes().map(type => {
                    console.log('Rendering model type option:', type);
                    return <Option key={type} value={type}>{type}</Option>;
                  })}
                </Select>
              </Form.Item>

              <Form.Item
                label="模型大小"
              >
                <Select
                  placeholder="请选择模型大小"
                  value={filterCriteria.modelSize}
                  onChange={(value) => handleFilterChange('modelSize', value)}
                  allowClear
                >
                  {getModelSizes().map(size => {
                    console.log('Rendering model size option:', size);
                    return <Option key={size} value={size}>{size}</Option>;
                  })}
                </Select>
              </Form.Item>

              <Form.Item
                label="特殊功能"
              >
                <Select
                  mode="multiple"
                  placeholder="请选择特殊功能"
                  value={filterCriteria.specialFeatures}
                  onChange={handleSpecialFeaturesChange}
                  allowClear
                >
                  {getSpecialFeatures().map(feature => {
                    console.log('Rendering special feature option:', feature);
                    return <Option key={feature} value={feature}>{feature}</Option>;
                  })}
                </Select>
              </Form.Item>
            </Panel>
          </Collapse>

          <Form.Item
            name="model_ids"
            label="包含的模型"
            rules={[{ required: true, message: '请选择至少一个模型!' }]}
          >
            <Select
              mode="multiple"
              placeholder="请选择模型"
              optionFilterProp="label"
              filterOption={(input, option) =>
                (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
              }
              allowClear
            >
              {filteredModels.filter(model => !model.deleted && model.enabled).map(model => {
                // 检查模型所属的提供商是否启用
                const provider = providersList.find(p => p.id === model.provider);
                const isProviderEnabled = provider ? provider.enabled : false;

                // 模型选项应该在以下情况下禁用
                const isOptionDisabled = model.deleted || !model.enabled;

                // 获取模型指标信息
                const metrics = model.metrics || {};
                const capabilities = metrics.capabilities || {};
                const performance = metrics.performance || {};
                const specialFeatures = capabilities.special_features || [];

                return (
                  <Option
                    key={model.id}
                    value={model.id}
                    disabled={isOptionDisabled}
                    label={`${model.name || model.id}${model.deleted ? ' (已删除)' :
                      (!model.enabled && !isProviderEnabled) ? ' (已禁用)' : ''}`}
                  >
                    <div>
                      <div>
                        {model.name || model.id} {model.deleted ? '(已删除)' :
                          (!model.enabled && !isProviderEnabled) ? '(已禁用)' : ''}
                      </div>
                      {capabilities.model_type && (
                        <div style={{ fontSize: '12px', color: '#666' }}>
                          类型: {capabilities.model_type} | 大小: {capabilities.model_size || 'N/A'}
                        </div>
                      )}
                      {specialFeatures.length > 0 && (
                        <div style={{ fontSize: '12px', color: '#666' }}>
                          功能: {specialFeatures.join(', ')}
                        </div>
                      )}
                    </div>
                  </Option>
                );
              })}
            </Select>
          </Form.Item>

          <Form.Item
            name="strategy"
            label="路由策略"
            rules={[{ required: true, message: '请选择路由策略!' }]}
          >
            <Select placeholder="请选择路由策略">
              <Option value="round_robin">轮询</Option>
              <Option value="random">随机</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="enabled"
            label="启用状态"
            valuePropName="checked"
          >
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </PageContainer>
  );
};

export default VirtualModelsPage;