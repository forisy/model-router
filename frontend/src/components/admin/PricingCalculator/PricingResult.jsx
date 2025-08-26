import React from 'react';
import { 
  Card, 
  Space, 
  Typography,
  Divider,
  Table,
  Descriptions
} from 'antd';

const { Text, Title } = Typography;

const PricingResult = ({ result }) => {
  // 准备token使用详情数据
  const tokenUsageData = result ? Object.entries(result.token_usage).map(([key, value]) => ({
    key,
    tokenType: key,
    count: value
  })) : [];

  const tokenUsageColumns = [
    {
      title: 'Token类型',
      dataIndex: 'tokenType',
      key: 'tokenType',
    },
    {
      title: '数量',
      dataIndex: 'count',
      key: 'count',
      render: (count) => `${count?.toLocaleString() || 0} tokens`
    }
  ];

  return (
    result && (
      <Card title="计算结果">
        <Space direction="vertical" style={{ width: '100%' }}>
          <Descriptions column={1} size="small" bordered>
            <Descriptions.Item label="提供商">{result.provider_id}</Descriptions.Item>
            <Descriptions.Item label="模型">{result.model_name}</Descriptions.Item>
            <Descriptions.Item label="模式">{result.mode}</Descriptions.Item>
          </Descriptions>
          
          <Divider />
          
          <Text strong>Token使用详情:</Text>
          <Table 
            dataSource={tokenUsageData} 
            columns={tokenUsageColumns} 
            pagination={false} 
            size="small"
            showHeader={false}
          />
          
          <Divider />
          
          <Title level={4} style={{ color: '#1890ff', margin: 0 }}>
            总成本: ¥{result.cost.toFixed(6)}
          </Title>
          
          <Text type="secondary" style={{ fontSize: '12px' }}>
            * 成本基于阶梯定价计算，价格单位为人民币每1000个Token
          </Text>
        </Space>
      </Card>
    )
  );
};

export default PricingResult;