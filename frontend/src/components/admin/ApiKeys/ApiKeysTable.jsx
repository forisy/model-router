import React from 'react';
import { Table, Button, Popconfirm, Space, Switch, Typography } from 'antd';

const { Title } = Typography;

const ApiKeysTable = ({ apiKeyPools, loading, onEdit, onDelete, onToggleEnabled }) => {
  const columns = [
    {
      title: '状态',
      dataIndex: 'enabled',
      key: 'enabled',
      render: (enabled, record) => (
        <Switch
          checked={enabled}
          onChange={(checked) => onToggleEnabled(record.id, checked)}
          checkedChildren="启用"
          unCheckedChildren="禁用"
        />
      ),
    },
    {
      title: '提供商 ID',
      dataIndex: 'provider_id',
      key: 'provider_id',
    },
    {
      title: 'API Key',
      dataIndex: 'api_key',
      key: 'api_key',
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space size="middle">
          <Button type="link" onClick={() => onEdit(record)}>
            编辑
          </Button>
          <Popconfirm
            title="确定删除吗?"
            onConfirm={() => onDelete(record.id)}
            okText="是"
            cancelText="否"
          >
            <Button type="link" danger>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <Table
      dataSource={apiKeyPools.map(key => ({ ...key, key: key.id }))}
      columns={columns}
      pagination={{ pageSize: 10 }}
      loading={loading}
    />
  );
};

export default ApiKeysTable;