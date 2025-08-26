import React from 'react';
import { Table, Button, Popconfirm, Space, Switch, Tag } from 'antd';
import { useVirtualModels } from '../Models/useVirtualModels';

const ModelsTable = ({ models, loading, onEdit, onDelete, onToggleEnabled, selectedRowKeys, onSelectionChange, pagination }) => {
  // 使用 React Query 获取虚拟模型
  const { data: virtualModels = [], isLoading: isVirtualModelsLoading } = useVirtualModels();

  // 查找引用了指定模型的虚拟模型
  const findReferencingVirtualModels = (modelId) => {
    return virtualModels.filter(vm => 
      vm.model_ids && vm.model_ids.includes(modelId)
    );
  };

  const columns = [
    {
      title: '状态',
      dataIndex: 'enabled',
      key: 'enabled',
      render: (enabled, record) => (
        <Switch 
          checked={enabled} 
          onChange={(checked) => onToggleEnabled(record.id, checked)}
          disabled={record.synced}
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
      title: '同步状态',
      dataIndex: 'synced',
      key: 'synced',
      render: (synced) => (
        <Tag color={synced ? 'green' : 'red'}>
          {synced ? '已同步' : '未同步'}
        </Tag>
      ),
      width: 100,
      filters: [
        { text: '已同步', value: true },
        { text: '未同步', value: false },
      ],
      onFilter: (value, record) => record.synced === value,
    },
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      sorter: (a, b) => a.id.localeCompare(b.id),
    },
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      sorter: (a, b) => a.name.localeCompare(b.name),
    },
    {
      title: '提供商',
      dataIndex: 'provider',
      key: 'provider',
      sorter: (a, b) => a.provider.localeCompare(b.provider),
    },
    {
      title: '继承自',
      dataIndex: 'extends',
      key: 'extends',
      width: 200,
      render: (extends_list) => extends_list && extends_list.length > 0 ? extends_list.join(', ') : '无',
    },
    {
      title: '虚拟模型引用',
      key: 'virtual_models',
      width: 200,
      render: (_, record) => {
        const referencingVMs = findReferencingVirtualModels(record.id);
        return (
          <div>
            {referencingVMs.map(vm => (
              <Tag key={vm.id} color="blue">{vm.name}</Tag>
            ))}
            {referencingVMs.length === 0 && <span>无</span>}
          </div>
        );
      },
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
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

  // 行选择配置
  const rowSelection = {
    selectedRowKeys,
    onChange: onSelectionChange,
    selections: [
      Table.SELECTION_ALL,
      Table.SELECTION_INVERT,
      Table.SELECTION_NONE,
    ],
  };

  return (
    <Table 
      columns={columns} 
      dataSource={models} 
      rowKey="id"
      scroll={{ x: true }}
      size="small"
      bordered
      loading={loading || isVirtualModelsLoading}
      style={{ width: '100%' }}
      rowSelection={rowSelection}
      pagination={pagination}
    />
  );
};

export default ModelsTable;