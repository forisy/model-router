import React from 'react';
import { 
  Card,
  Table,
  Spin,
  Tag
} from 'antd';

const UsageTable = ({ usageRecords, loading, pagination, onPaginationChange }) => {
  // 表格列定义
  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '模型名称',
      dataIndex: 'model_name',
      key: 'model_name',
      width: 200,
      render: (text, record) => {
        // 如果有虚拟模型名称，显示虚拟模型名称并用标签标识
        if (record.virtual_model_name) {
          return (
            <>
              {record.virtual_model_name}
              <Tag color="blue" style={{ marginLeft: 8 }}>虚拟</Tag>
              <br />
              <span style={{ fontSize: '12px', color: '#888' }}>{text}</span>
            </>
          );
        }
        return text;
      }
    },
    {
      title: '提供商',
      dataIndex: 'provider_id',
      key: 'provider_id',
      width: 150,
    },
    {
      title: '模式',
      dataIndex: 'mode',
      key: 'mode',
      width: 100,
      render: (text) => {
        if (text === 'thinking') {
          return <Tag color="orange">思考</Tag>;
        } else {
          return <Tag color="blue">标准</Tag>;
        }
      }
    },
    {
      title: '提示词Token',
      dataIndex: 'prompt_tokens',
      key: 'prompt_tokens',
      width: 120,
      sorter: (a, b) => a.prompt_tokens - b.prompt_tokens,
    },
    {
      title: '完成Token',
      dataIndex: 'completion_tokens',
      key: 'completion_tokens',
      width: 120,
      sorter: (a, b) => a.completion_tokens - b.completion_tokens,
    },
    {
      title: '缓存Token',
      dataIndex: 'cached_tokens',
      key: 'cached_tokens',
      width: 120,
      sorter: (a, b) => (a.cached_tokens || 0) - (b.cached_tokens || 0),
      render: (text) => text || 0,
    },
    {
      title: '音频Token',
      dataIndex: 'audio_tokens',
      key: 'audio_tokens',
      width: 120,
      sorter: (a, b) => (a.audio_tokens || 0) - (b.audio_tokens || 0),
      render: (text) => text || 0,
    },
    {
      title: '推理Token',
      dataIndex: 'reasoning_tokens',
      key: 'reasoning_tokens',
      width: 120,
      sorter: (a, b) => (a.reasoning_tokens || 0) - (b.reasoning_tokens || 0),
      render: (text) => text || 0,
    },
    {
      title: '总Token',
      dataIndex: 'total_tokens',
      key: 'total_tokens',
      width: 120,
      sorter: (a, b) => a.total_tokens - b.total_tokens,
    },
    {
      title: '成本',
      dataIndex: 'cost',
      key: 'cost',
      width: 120,
      sorter: (a, b) => parseFloat(a.cost) - parseFloat(b.cost),
      render: (text) => `${text}`,
    },
    {
      title: '时间',
      dataIndex: 'timestamp',
      key: 'timestamp',
      width: 200
    },
  ];

  return (
    <Card title="用量记录详情">
      <Spin spinning={loading}>
        <Table
          dataSource={usageRecords}
          columns={columns}
          rowKey="id"
          pagination={{
            current: pagination.current,
            pageSize: pagination.pageSize,
            total: pagination.total,
            showSizeChanger: true,
            showQuickJumper: true,
            pageSizeOptions: ['10', '20', '50', '100'],
            showTotal: (total, range) => `第 ${range[0]}-${range[1]} 条，共 ${total} 条`,
            onChange: onPaginationChange,
            onShowSizeChange: onPaginationChange
          }}
          scroll={{ x: true }}
        />
      </Spin>
    </Card>
  );
};

export default UsageTable;