import React, { useState } from 'react';
import {
  Card,
  List,
  Typography,
  Space,
  Button,
  Popconfirm,
  Tag,
  Divider,
  Row,
  Col,
  Input,
  Collapse,
  Statistic
} from 'antd';
import { SearchOutlined, ClearOutlined, DownOutlined, RightOutlined, BarChartOutlined } from '@ant-design/icons';

const { Text, Title } = Typography;

const ModelList = ({ providerId, models, onEditModel, onEditTokenPricing, onDeleteModel, onCopyModel }) => {
  const [searchText, setSearchText] = useState('');

  // 筛选模型组
  const filterModels = (models) => {
    if (!searchText) return models;
    
    return models.filter(model => {
      return model.group_name.toLowerCase().includes(searchText.toLowerCase()) ||
             model.model_names.some(name => name.toLowerCase().includes(searchText.toLowerCase())) ||
             model.mode.toLowerCase().includes(searchText.toLowerCase()) ||
             model.token_pricing.some(pricing => 
               pricing.token_type.toLowerCase().includes(searchText.toLowerCase())
             );
    });
  };

  // 清除筛选
  const clearFilters = () => {
    setSearchText('');
  };

  const filteredModels = filterModels(models);
  const hasActiveFilters = searchText;

  return (
    <Card size="small" title="模型组列表" style={{ margin: '10px 0' }}>
      {/* 模型组筛选区域 */}
      <div style={{ marginBottom: '16px', display: 'flex', gap: '12px' }}>
        <Input
          placeholder="搜索模型组名称、模型名称、模式或Token类型..."
          prefix={<SearchOutlined />}
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          allowClear
          style={{ flex: 1, maxWidth: '300px' }}
        />
        {hasActiveFilters && (
          <Button 
            icon={<ClearOutlined />} 
            onClick={clearFilters}
            size="small"
          >
            清除
          </Button>
        )}
      </div>
      
      {filteredModels.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '20px', color: '#999' }}>
          <SearchOutlined style={{ fontSize: '24px', marginBottom: '8px' }} />
          <div>没有找到匹配的模型组</div>
          {hasActiveFilters && (
            <div style={{ marginTop: '8px' }}>
              <Button type="link" onClick={clearFilters}>清除筛选条件</Button>
            </div>
          )}
        </div>
      ) : (
        <List
          dataSource={filteredModels}
          renderItem={(model, index) => (
            <List.Item
              style={{ 
                flexDirection: 'column', 
                alignItems: 'stretch',
                padding: '16px 0',
                borderBottom: index < filteredModels.length - 1 ? '1px solid #f0f0f0' : 'none'
              }}
            >
              {/* 模型组基本信息 */}
              <div style={{ marginBottom: '12px' }}>
                <Space size="middle" wrap>
                  <Title level={5} style={{ margin: 0 }}>
                    {model.group_name}
                  </Title>
                  <Tag color={model.mode === 'standard' ? 'blue' : 'green'}>
                    {model.mode === 'standard' ? '标准模式' : '深度思考模式'}
                  </Tag>
                  <Tag color="purple">
                    <BarChartOutlined /> {model.token_pricing.length} 种Token类型
                  </Tag>
                </Space>
                <div style={{ marginTop: '8px' }}>
                  <Text type="secondary" style={{ fontSize: '12px' }}>模型列表: </Text>
                  {model.model_names?.map((modelName, index) => (
                    <Tag key={index} color="default" style={{ fontSize: '11px', margin: '2px' }}>
                      {modelName}
                    </Tag>
                  ))}
                </div>
              </div>
              
              {/* 定价策略概览和详情 */}
              <div 
                style={{ 
                  backgroundColor: '#fafafa', 
                  padding: '12px', 
                  borderRadius: '4px',
                  marginBottom: '12px'
                }}
              >
                <Text strong style={{ display: 'block', marginBottom: '8px' }}>
                  定价策略:
                </Text>
                
                {/* 简化概览 */}
                <div style={{ marginBottom: '12px' }}>
                  {model.token_pricing.map((pricing, pricingIndex) => (
                    <div key={pricingIndex} style={{ 
                      display: 'inline-block', 
                      marginRight: '16px', 
                      marginBottom: '8px' 
                    }}>
                      <Tag color="blue">
                        {pricing.token_type}: {pricing.tiers.length}个阶梯
                      </Tag>
                    </div>
                  ))}
                </div>
                
                {/* 详细定价策略 - 使用折叠面板 */}
                <Collapse 
                  bordered={false} 
                  expandIcon={({ isActive }) => isActive ? <DownOutlined /> : <RightOutlined />}
                  ghost
                  items={[
                    {
                      key: '1',
                      label: <Text type="secondary">查看详情</Text>,
                      children: (
                        <div style={{ marginTop: '8px' }}>
                          {model.token_pricing.map((pricing, pricingIndex) => (
                            <Card 
                              key={pricingIndex} 
                              size="small" 
                              title={<Text strong>{pricing.token_type}</Text>}
                              style={{ marginBottom: '12px' }}
                            >
                              {pricing.tiers.map((tier, tierIndex) => (
                                <div 
                                  key={tierIndex} 
                                  style={{ 
                                    padding: '8px 0',
                                    borderBottom: tierIndex < pricing.tiers.length - 1 ? '1px dashed #e8e8e8' : 'none'
                                  }}
                                >
                                  <Space direction="vertical" size="small">
                                    <Text strong>阶梯 #{tierIndex + 1}</Text>
                                    <Space size="large">
                                      <Text>
                                        {tier.limit === -1 
                                          ? '限额: 无限制' 
                                          : `限额: ${(tier.limit).toLocaleString()}K tokens`}
                                      </Text>
                                      <Text>
                                        价格: ¥{tier.price_per_1k.toFixed(4)}/1K tokens
                                      </Text>
                                    </Space>
                                  </Space>
                                </div>
                              ))}
                            </Card>
                          ))}
                        </div>
                      )
                    }
                  ]}
                />
              </div>
              
              {/* 操作按钮 */}
              <div style={{ textAlign: 'right' }}>
                <Space size="middle">
                  <Button
                    type="primary"
                    size="small"
                    onClick={() => onEditModel(providerId, model)}
                  >
                    编辑模型组
                  </Button>
                  <Button
                    size="small"
                    onClick={() => onCopyModel(providerId, model)}
                  >
                    复制模型组
                  </Button>
                  <Button
                    size="small"
                    onClick={() => onEditTokenPricing(providerId, model)}
                  >
                    编辑定价
                  </Button>
                  <Popconfirm
                    title="确定要删除此模型组吗？"
                    onConfirm={() => onDeleteModel(providerId, model)}
                    okText="确定"
                    cancelText="取消"
                  >
                    <Button
                      size="small"
                      danger
                    >
                      删除
                    </Button>
                  </Popconfirm>
                </Space>
              </div>
            </List.Item>
          )}
        />
      )}
    </Card>
  );
};

export default ModelList;