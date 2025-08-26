import React from 'react';
import { Table, Button, Popconfirm, Space, Switch, Typography, Tag } from 'antd';
import { useProviderModelSync } from './useProviderModelSync';

const { Text } = Typography;

const ProvidersTable = ({ providers, loading, onEdit, onDelete, onToggleEnabled }) => {
  // 添加调试信息
  console.log('Providers data:', providers);
  
  const { mutateAsync: syncProviderModels, isPending: isProviderSyncing } = useProviderModelSync();
  
  const [syncingProviderId, setSyncingProviderId] = React.useState(null);
  
  const handleSyncProvider = async (providerId) => {
    try {
      setSyncingProviderId(providerId);
      await syncProviderModels(providerId);
      setSyncingProviderId(null);
    } catch (error) {
      // 错误处理已经在 useProviderModelSync 中完成
      console.error(`同步提供商 ${providerId} 的模型失败:`, error);
      setSyncingProviderId(null);
    }
  };

  const columns = [
    {
      title: '状态',
      dataIndex: 'enabled',
      key: 'enabled',
      render: (enabled, record) => (
        <Switch 
          checked={enabled !== undefined ? enabled : true} 
          onChange={(checked) => onToggleEnabled(record.id, checked)}
        />
      ),
      width: 80,
      filters: [
        { text: '是', value: true },
        { text: '否', value: false },
      ],
      onFilter: (value, record) => (record.enabled !== undefined ? record.enabled : true) === value,
    },
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 100,
      render: (text) => text ? <Text code>{text}</Text> : <Text code>无</Text>,
    },
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (text, record) => text || record.id || '无',
      width: 150,
    },
    {
      title: '接口风格',
      dataIndex: 'api_style',
      key: 'api_style',
      render: (text) => text || 'openai',
      width: 120,
      filters: [
        { text: 'OpenAI风格', value: 'openai' },
        { text: 'Anthropic风格', value: 'anthropic' },
        { text: 'Gemini风格', value: 'gemini' },
      ],
      onFilter: (value, record) => (record.api_style || 'openai') === value,
    },
    {
      title: 'URL配置',
      key: 'urls',
      width: 300,
      render: (_, record) => (
        <div>
          <div><Text strong>API URL:</Text> {record.api_base || '无'}</div>
          <div><Text strong>Models URL:</Text> {record.endpoints?.list_models || record.models_url || '/v1/models'}</div>
          <div><Text strong>Chat 端点:</Text> {record.endpoints?.create_chat || '/v1/chat/completions'}</div>
        </div>
      ),
    },
    {
      title: 'Method',
      dataIndex: 'method',
      key: 'method',
      width: 100,
      render: (text) => text || 'POST',
    },
    {
      title: 'Timeout',
      dataIndex: 'timeout',
      key: 'timeout',
      width: 100,
      render: (text) => text !== undefined ? text : '30',
    },
    {
      title: '代理',
      dataIndex: 'proxy',
      key: 'proxy',
      width: 150,
      render: (proxy) => {
        if (!proxy || (!proxy.http && !proxy.https)) {
          return '无';
        }
        return (
          <div>
            {proxy.http && <Tag color="blue">HTTP</Tag>}
            {proxy.https && <Tag color="green">HTTPS</Tag>}
          </div>
        );
      },
    },
    {
      title: '认证类型',
      dataIndex: ['authentication', 'type'],
      key: 'authentication_type',
      render: (type) => type || '无',
      width: 120,
    },
    {
      title: '认证头/参数',
      dataIndex: ['authentication', 'header'],
      key: 'authentication_header',
      render: (header, record) => {
        if (record.authentication?.type === 'query_key') {
          return record.authentication?.query_param || 'key';
        }
        return header || '无';
      },
      width: 150,
    },
    {
      title: '认证Token/Key',
      dataIndex: ['authentication', 'token'],
      key: 'authentication_token',
      render: (token, record) => {
        if (record.authentication?.type === 'query_key') {
          return record.authentication?.key ? '******' : '无';
        }
        return token ? '******' : '无';
      },
      width: 150,
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_, record) => (
        <Space size="middle">
          <Button 
            type="link" 
            onClick={() => handleSyncProvider(record.id)}
            loading={isProviderSyncing && record.id === syncingProviderId}
          >
            同步模型
          </Button>
          <Button type="link" onClick={() => onEdit(record)}>编辑</Button>
          <Popconfirm
            title="确定删除吗?"
            onConfirm={() => onDelete(record.id)}
            okText="是"
            cancelText="否"
          >
            <Button type="link" danger>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={providers}
      rowKey="id"
      loading={loading}
      pagination={{ pageSize: 10 }}
      scroll={{ x: true }}
      size="small"
      bordered
      style={{ width: '100%' }}
    />
  );
};

export default ProvidersTable;