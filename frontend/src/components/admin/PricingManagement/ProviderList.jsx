import React, { useState, useEffect } from 'react';
import {
  Table,
  Button,
  Space,
  Typography,
  Popconfirm,
  Tag,
  Spin,
  Card,
  Row,
  Col,
  Input,
  Select,
  Tooltip
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  DatabaseOutlined,
  AppstoreOutlined,
  SearchOutlined,
  ClearOutlined,
  BulbOutlined
} from '@ant-design/icons';
import ModelList from './ModelList';
import styles from './ProviderList.module.css';

const { Title, Text } = Typography;
const { Option } = Select;

const ProviderList = ({
  pricingConfig,
  loading,
  onAddProvider,
  onEditProvider,
  onDeleteProvider,
  onAddModel,
  onEditModel,
  onEditTokenPricing,
  onDeleteModel,
  onCopyModel,
  refreshKey // 添加 refreshKey 属性
}) => {
  const [expandedRows, setExpandedRows] = useState([]);
  const [searchText, setSearchText] = useState('');
  const [modelSearchText, setModelSearchText] = useState('');
  const [selectedMode, setSelectedMode] = useState('');

  // 当定价配置或 refreshKey 发生变化时，更新展开的行
  useEffect(() => {
    // 保持已展开的行状态
    const currentProviderIds = Object.keys(pricingConfig.providers || {});
    setExpandedRows(prev => prev.filter(id => currentProviderIds.includes(id)));
  }, [pricingConfig, refreshKey]); // 添加 refreshKey 作为依赖

  // 处理行展开/收起
  const handleExpand = (expanded, record) => {
    if (expanded) {
      setExpandedRows([...expandedRows, record.providerId]);
    } else {
      setExpandedRows(expandedRows.filter(id => id !== record.providerId));
    }
  };

  // 清除所有筛选条件
  const clearFilters = () => {
    setSearchText('');
    setModelSearchText('');
    setSelectedMode('');
  };

  // 筛选提供商
  const filterProviders = (providers) => {
    if (!searchText && !selectedMode) return providers;

    return providers.filter(([providerId, providerData]) => {
      // 筛选提供商ID
      const matchesSearch = !searchText ||
        providerId.toLowerCase().includes(searchText.toLowerCase());

      // 筛选模型模式
      if (selectedMode) {
        const hasMatchingModel = providerData.models?.some(model =>
          model.mode === selectedMode
        );
        return matchesSearch && hasMatchingModel;
      }

      return matchesSearch;
    });
  };

  // 筛选模型
  const filterModels = (models) => {
    if (!modelSearchText) return models;

    return models.filter(model => {
      return model.model_name.toLowerCase().includes(modelSearchText.toLowerCase());
    });
  };

  const columns = [
    {
      title: '提供商信息',
      key: 'providerInfo',
      render: (_, record) => (
        <Space align="start">
          <DatabaseOutlined style={{ fontSize: '20px', color: '#1890ff' }} />
          <div>
            <Text strong style={{ fontSize: '16px' }}>{record.providerId}</Text>
            <br />
            <Text type="secondary">
              <AppstoreOutlined /> {record.models.length} 个模型
            </Text>
          </div>
        </Space>
      )
    },
    {
      title: '操作',
      key: 'actions',
      width: 300,
      render: (_, record) => (
        <Space>
          {record.providerId !== 'default' && (
            <Button
              type="primary"
              icon={<EditOutlined />}
              onClick={() => onEditProvider(record.providerId)}
            >
              编辑提供商
            </Button>
          )}
          <Button
            type="default"
            icon={<PlusOutlined />}
            onClick={() => onAddModel(record.providerId)}
          >
            添加模型
          </Button>
          {record.providerId !== 'default' && (
            <Popconfirm
              title="确定要删除此提供商吗？"
              description="此操作将删除该提供商及其所有模型配置"
              onConfirm={() => onDeleteProvider(record.providerId)}
              okText="确定"
              cancelText="取消"
            >
              <Button
                danger
                icon={<DeleteOutlined />}
              >
                删除提供商
              </Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  // 将定价配置转换为表格数据并应用筛选
  const filteredProviders = filterProviders(Object.entries(pricingConfig.providers || {}));
  const tableData = filteredProviders.map(([providerId, providerData]) => ({
    key: providerId,
    providerId,
    models: filterModels(providerData.models || [])
  }));

  // 检查是否有活动的筛选条件
  const hasActiveFilters = searchText || modelSearchText || selectedMode;

  return (
    <Spin spinning={loading}>
      {/* 筛选区域 */}
      <Card size="small" style={{ marginBottom: '20px', backgroundColor: '#fafafa' }}>
        <Row gutter={16}>
          <Col span={8}>
            <Input
              placeholder="搜索提供商ID..."
              prefix={<SearchOutlined />}
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              allowClear
            />
          </Col>
          <Col span={8}>
            <Input
              placeholder="搜索模型名称..."
              prefix={<SearchOutlined />}
              value={modelSearchText}
              onChange={(e) => setModelSearchText(e.target.value)}
              allowClear
            />
          </Col>
          <Col span={8}>
            <Select
              placeholder="筛选模式"
              value={selectedMode || undefined}
              onChange={(value) => setSelectedMode(value)}
              allowClear
              style={{ width: '100%' }}
            >
              <Option value="standard">标准模式</Option>
              <Option value="thinking">深度思考模式</Option>
            </Select>
          </Col>
        </Row>

        {hasActiveFilters && (
          <div style={{ marginTop: '12px', textAlign: 'right' }}>
            <Button
              icon={<ClearOutlined />}
              onClick={clearFilters}
              size="small"
            >
              清除筛选
            </Button>
          </div>
        )}
      </Card>

      <Table
        dataSource={tableData}
        columns={columns}
        pagination={false}
        expandable={{
          expandedRowRender: (record) => (
            <div style={{ margin: '20px 0' }}>
              <ModelList
                providerId={record.providerId}
                models={record.models}
                onEditModel={onEditModel}
                onEditTokenPricing={onEditTokenPricing}
                onDeleteModel={onDeleteModel}
                onCopyModel={onCopyModel}
              />
            </div>
          ),
          rowExpandable: (record) => record.models.length > 0,
          onExpand: handleExpand,
          expandedRowKeys: expandedRows,
          expandRowByClick: true,
          expandedRowClassName: () => styles.expandedRow
        }}
        rowClassName={(record) => record.providerId === 'default' ? styles.defaultProvider : ''}
        locale={{
          emptyText: '没有找到匹配的提供商或模型'
        }}
      />

    </Spin>
  );
};

export default ProviderList;