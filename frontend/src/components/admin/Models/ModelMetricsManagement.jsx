import React, { useState, useEffect, useMemo } from 'react';
import { Table, Button, Modal, Form, Select, Tag, Space, Card, Row, Col, Input } from 'antd';
import { EditOutlined, FilterOutlined } from '@ant-design/icons';
import { useModels } from './useModels';
import { useProviders } from '../ApiKeys/useApiKeyPools';
import { useUpdateModelMetrics } from './useModels';

const { Option } = Select;
const { TextArea } = Input;

const ModelMetricsManagement = () => {
  const [modalVisible, setModalVisible] = useState(false);
  const [editingModel, setEditingModel] = useState(null);
  const [form] = Form.useForm();
  const [filterCriteria, setFilterCriteria] = useState({
    modelType: undefined,
    modelSize: undefined,
    specialFeatures: []
  });

  // 使用 React Query 获取模型和提供商数据
  const { data: modelsResponse = { data: [], pagination: null }, isLoading: modelsLoading, refetch: refetchModels } = useModels({ include_disabled: 'true' });
  const models = modelsResponse.data || [];
  const { data: providersList = [], isLoading: providersLoading } = useProviders();

  // 使用更新模型指标的 mutation hook
  const { mutate: updateModelMetrics } = useUpdateModelMetrics();

  // 根据筛选条件过滤模型
  const filteredModels = useMemo(() => {
    if (!models || models.length === 0) {
      return [];
    }

    let result = [...models];

    // 根据模型类型筛选
    if (filterCriteria.modelType) {
      result = result.filter(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_type === filterCriteria.modelType;
      });
    }

    // 根据模型大小筛选
    if (filterCriteria.modelSize) {
      result = result.filter(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_size === filterCriteria.modelSize;
      });
    }

    // 根据特殊功能筛选
    if (filterCriteria.specialFeatures && filterCriteria.specialFeatures.length > 0) {
      result = result.filter(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        const specialFeatures = capabilities.special_features || [];
        return filterCriteria.specialFeatures.every(feature => specialFeatures.includes(feature));
      });
    }

    return result;
  }, [models, filterCriteria]);

  const handleEditMetrics = (record) => {
    setEditingModel(record);
    const metrics = record.metrics || {};
    const capabilities = metrics.capabilities || {};
    const performance = metrics.performance || {};
    const specialFeatures = capabilities.special_features || [];

    form.setFieldsValue({
      model_type: capabilities.model_type,
      model_size: capabilities.model_size,
      special_features: specialFeatures,
      speed: performance.speed,
      cost: performance.cost
    });
    setModalVisible(true);
  };

  const handleOk = async () => {
    try {
      const values = await form.validateFields();

      // 构造指标数据
      const metricsData = {
        capabilities: {
          model_type: values.model_type,
          model_size: values.model_size,
          special_features: values.special_features || []
        },
        performance: {
          speed: values.speed,
          cost: values.cost
        }
      };

      // 更新模型指标
      updateModelMetrics({ modelId: editingModel.id, metricsData }, {
        onSuccess: () => {
          setModalVisible(false);
          refetchModels();
        }
      });
    } catch (error) {
      console.error('操作失败:', error);
    }
  };

  const handleCancel = () => {
    setModalVisible(false);
  };

  const handleFilterChange = (field, value) => {
    setFilterCriteria(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleSpecialFeaturesChange = (features) => {
    setFilterCriteria(prev => ({
      ...prev,
      specialFeatures: features
    }));
  };

  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      sorter: (a, b) => a.id.localeCompare(b.id),
    },
    {
      title: '提供商',
      dataIndex: 'provider',
      key: 'provider',
      sorter: (a, b) => a.provider.localeCompare(b.provider),
      render: (provider) => {
        const providerInfo = providersList.find(p => p.id === provider);
        return providerInfo ? providerInfo.name : provider;
      }
    },
    {
      title: '模型类型',
      key: 'model_type',
      render: (_, record) => {
        const metrics = record.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_type || 'N/A';
      },
      filters: Array.from(new Set(models.map(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_type;
      }))).filter(type => type).map(type => ({ text: type, value: type })),
      onFilter: (value, record) => {
        const metrics = record.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_type === value;
      }
    },
    {
      title: '模型大小',
      key: 'model_size',
      render: (_, record) => {
        const metrics = record.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_size || 'N/A';
      },
      filters: Array.from(new Set(models.map(model => {
        const metrics = model.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_size;
      }))).filter(size => size).map(size => ({ text: size, value: size })),
      onFilter: (value, record) => {
        const metrics = record.metrics || {};
        const capabilities = metrics.capabilities || {};
        return capabilities.model_size === value;
      }
    },
    {
      title: '特殊功能',
      key: 'special_features',
      render: (_, record) => {
        const metrics = record.metrics || {};
        const capabilities = metrics.capabilities || {};
        const specialFeatures = capabilities.special_features || [];
        return (
          <div>
            {specialFeatures.map(feature => (
              <Tag key={feature} color="blue">{feature}</Tag>
            ))}
          </div>
        );
      }
    },
    {
      title: '性能指标',
      key: 'performance',
      render: (_, record) => {
        const metrics = record.metrics || {};
        const performance = metrics.performance || {};
        return (
          <div>
            <div>速度: {performance.speed || 'N/A'}</div>
            <div>成本: {performance.cost || 'N/A'}</div>
          </div>
        );
      }
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => handleEditMetrics(record)}
          >
            编辑指标
          </Button>
        </Space>
      ),
    },
  ];

  // 获取所有唯一的模型类型和特殊功能
  const getModelTypes = useMemo(() => {
    const types = new Set();
    models.forEach(model => {
      const metrics = model.metrics || {};
      const capabilities = metrics.capabilities || {};
      if (capabilities.model_type) {
        types.add(capabilities.model_type);
      }
    });
    return Array.from(types);
  }, [models]);

  const getModelSizes = useMemo(() => {
    const sizes = new Set();
    models.forEach(model => {
      const metrics = model.metrics || {};
      const capabilities = metrics.capabilities || {};
      if (capabilities.model_size) {
        sizes.add(capabilities.model_size);
      }
    });
    return Array.from(sizes);
  }, [models]);

  const getSpecialFeatures = useMemo(() => {
    const features = new Set();
    models.forEach(model => {
      const metrics = model.metrics || {};
      const capabilities = metrics.capabilities || {};
      const specialFeatures = capabilities.special_features || [];
      specialFeatures.forEach(feature => features.add(feature));
    });
    return Array.from(features);
  }, [models]);

  return (
    <div>

      <Card title="筛选条件" size="small" style={{ marginBottom: 16 }}>
        <Row gutter={16}>
          <Col span={8}>
            <Form.Item
              label="模型类型"
            >
              <Select
                placeholder="请选择模型类型"
                value={filterCriteria.modelType}
                onChange={(value) => handleFilterChange('modelType', value)}
                allowClear
              >
                {getModelTypes.map(type => (
                  <Option key={type} value={type}>{type}</Option>
                ))}
              </Select>
            </Form.Item>
          </Col>

          <Col span={8}>
            <Form.Item
              label="模型大小"
            >
              <Select
                placeholder="请选择模型大小"
                value={filterCriteria.modelSize}
                onChange={(value) => handleFilterChange('modelSize', value)}
                allowClear
              >
                {getModelSizes.map(size => (
                  <Option key={size} value={size}>{size}</Option>
                ))}
              </Select>
            </Form.Item>
          </Col>

          <Col span={8}>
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
                {getSpecialFeatures.map(feature => (
                  <Option key={feature} value={feature}>{feature}</Option>
                ))}
              </Select>
            </Form.Item>
          </Col>
        </Row>
      </Card>

      <Table
        columns={columns}
        dataSource={filteredModels}
        rowKey="id"
        scroll={{ x: true }}
        size="small"
        bordered
        loading={modelsLoading || providersLoading}
        style={{ width: '100%' }}
      />

      <Modal
        title="编辑模型指标"
        open={modalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        width={600}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="model_type"
            label="模型类型"
            rules={[{ required: true, message: '请选择模型类型!' }]}
          >
            <Select placeholder="请选择模型类型">
              <Option value="text-generation">文本生成</Option>
              <Option value="embedding">嵌入</Option>
              <Option value="multimodal">多模态</Option>
              <Option value="audio">音频</Option>
              <Option value="reranking">重排</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="model_size"
            label="模型大小"
            rules={[{ required: true, message: '请选择模型大小!' }]}
          >
            <Select placeholder="请选择模型大小">
              <Option value="small">小型</Option>
              <Option value="medium">中型</Option>
              <Option value="large">大型</Option>
              <Option value="unknown">未知</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="special_features"
            label="特殊功能"
          >
            <Select
              mode="multiple"
              placeholder="请选择特殊功能"
              allowClear
            >
              <Option value="vision">视觉处理</Option>
              <Option value="function_calling">函数调用</Option>
              <Option value="instruction_following">指令遵循</Option>
              <Option value="chat_optimized">聊天优化</Option>
              <Option value="streaming">流式响应</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="speed"
            label="速度"
            rules={[{ required: true, message: '请选择速度等级!' }]}
          >
            <Select placeholder="请选择速度等级">
              <Option value="fast">快速</Option>
              <Option value="medium">中等</Option>
              <Option value="slow">慢速</Option>
              <Option value="unknown">未知</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="cost"
            label="成本"
            rules={[{ required: true, message: '请选择成本等级!' }]}
          >
            <Select placeholder="请选择成本等级">
              <Option value="low">低成本</Option>
              <Option value="medium">中等成本</Option>
              <Option value="high">高成本</Option>
              <Option value="unknown">未知</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default ModelMetricsManagement;