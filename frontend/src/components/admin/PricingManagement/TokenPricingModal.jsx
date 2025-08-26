import React, { useState, useEffect, useReducer } from 'react';
import { 
  Modal, 
  Form, 
  Select, 
  InputNumber, 
  Card, 
  Typography, 
  Divider,
  Row,
  Col,
  Button,
  Space,
  Input,
  Table,
  Tag
} from 'antd';
import { PlusOutlined, DeleteOutlined, InfoCircleOutlined } from '@ant-design/icons';

const { Option } = Select;
const { Text, Title } = Typography;

// 用于强制重新渲染的reducer
const forceUpdateReducer = (state) => state + 1;

// 预置的Token类型选项
const presetTokenTypes = [
  { value: 'prompt', label: 'Prompt Tokens' },
  { value: 'completion', label: 'Completion Tokens' },
  { value: 'cached', label: 'Cached Tokens' },
  { value: 'audio', label: 'Audio Tokens' },
  { value: 'image', label: 'Image Tokens' },
  { value: 'embedding', label: 'Embedding Tokens' }
];

const TokenPricingModal = ({ 
  visible, 
  form, 
  selectedModel, 
  onSave, 
  onCancel 
}) => {
  // 管理Token类型配置的数量
  const [tokenTypeConfigCount, setTokenTypeConfigCount] = useState(0);
  // 为每个token类型维护价格阶梯的状态
  const [tierCounts, setTierCounts] = useState({});
  // 用于强制重新渲染的state
  const [, forceUpdate] = useReducer(forceUpdateReducer, 0);

  // 当模态框打开或selectedModel改变时，初始化配置
  useEffect(() => {
    if (visible && selectedModel && selectedModel.token_pricing) {
      // 设置Token类型配置的数量
      setTokenTypeConfigCount(selectedModel.token_pricing.length);
      
      // 初始化每个配置的价格阶梯数量
      const initialTierCounts = {};
      selectedModel.token_pricing.forEach((pricing, index) => {
        initialTierCounts[index] = pricing.tiers.length;
      });
      setTierCounts(initialTierCounts);
      
      // 设置表单初始值
      setTimeout(() => {
        const initialValues = {};
        selectedModel.token_pricing.forEach((pricing, index) => {
          initialValues[`tokenType_${index}`] = pricing.token_type;
          pricing.tiers.forEach((tier, tierIndex) => {
            initialValues[`limit_${index}_${tierIndex}`] = tier.limit;
            initialValues[`price_${index}_${tierIndex}`] = tier.price_per_1k;
          });
        });
        form.setFieldsValue(initialValues);
      }, 100);
    }
  }, [visible, selectedModel, form]);

  // 添加新的Token类型配置
  const addTokenTypeConfig = () => {
    setTokenTypeConfigCount(prev => prev + 1);
    // 为新配置初始化一个价格阶梯
    setTierCounts(prev => ({
      ...prev,
      [tokenTypeConfigCount]: 1
    }));
  };

  // 删除Token类型配置
  const removeTokenTypeConfig = (index) => {
    // 不允许删除所有配置，至少保留一个
    if (tokenTypeConfigCount <= 1) {
      return;
    }
    
    setTokenTypeConfigCount(prev => prev - 1);
    
    // 删除对应的价格阶梯计数
    const newTierCounts = { ...tierCounts };
    delete newTierCounts[index];
    setTierCounts(newTierCounts);
    
    // 清除表单中被删除的字段值
    const fieldsToClear = [];
    fieldsToClear.push(`tokenType_${index}`);
    
    // 清除该配置下的所有价格阶梯字段
    const tierCount = tierCounts[index] || 1;
    for (let tierIdx = 0; tierIdx < tierCount; tierIdx++) {
      fieldsToClear.push(`limit_${index}_${tierIdx}`);
      fieldsToClear.push(`price_${index}_${tierIdx}`);
    }
    
    const clearValues = {};
    fieldsToClear.forEach(field => {
      clearValues[field] = undefined;
    });
    form.setFieldsValue(clearValues);
    
    // 重新索引后续的配置
    setTimeout(() => {
      const newValues = {};
      for (let i = index + 1; i < tokenTypeConfigCount; i++) {
        // 移动token类型字段
        const currentTokenType = form.getFieldValue(`tokenType_${i}`);
        if (currentTokenType !== undefined) {
          newValues[`tokenType_${i-1}`] = currentTokenType;
        }
        
        // 移动价格阶梯字段
        const currentTierCount = tierCounts[i] || 1;
        for (let tierIdx = 0; tierIdx < currentTierCount; tierIdx++) {
          const limit = form.getFieldValue(`limit_${i}_${tierIdx}`);
          const price = form.getFieldValue(`price_${i}_${tierIdx}`);
          if (limit !== undefined) {
            newValues[`limit_${i-1}_${tierIdx}`] = limit;
          }
          if (price !== undefined) {
            newValues[`price_${i-1}_${tierIdx}`] = price;
          }
        }
      }
      form.setFieldsValue(newValues);
    }, 0);
  };

  // 添加价格阶梯
  const addTier = (pricingIndex) => {
    setTierCounts(prev => ({
      ...prev,
      [pricingIndex]: (prev[pricingIndex] || 1) + 1
    }));
  };

  // 删除价格阶梯
  const removeTier = (pricingIndex, tierIndex) => {
    // 不允许删除所有阶梯，至少保留一个
    if (tierCounts[pricingIndex] <= 1) {
      return;
    }
    
    setTierCounts(prev => ({
      ...prev,
      [pricingIndex]: prev[pricingIndex] - 1
    }));
    
    // 清除表单中被删除的字段值
    form.setFieldsValue({
      [`limit_${pricingIndex}_${tierIndex}`]: undefined,
      [`price_${pricingIndex}_${tierIndex}`]: undefined
    });
  };

  return (
    <Modal
      title="编辑Token成本策略"
      open={visible}
      onOk={onSave}
      onCancel={onCancel}
      width={900}
      okText="保存"
      cancelText="取消"
      destroyOnHidden
    >
      {selectedModel && (
        <div>
          <div style={{ 
            backgroundColor: '#e6f7ff', 
            padding: '12px', 
            borderRadius: '4px',
            marginBottom: '20px'
          }}>
            <Title level={5} style={{ margin: 0 }}>
              模型: {selectedModel.model_name} ({selectedModel.mode === 'standard' ? '标准模式' : '深度思考模式'})
            </Title>
          </div>
          
          <Form form={form} layout="vertical">
            {Array.from({ length: tokenTypeConfigCount }).map((_, index) => {
              // 获取当前配置的价格阶梯数量
              const currentTierCount = tierCounts[index] || 1;
              
              return (
                <Card 
                  key={index} 
                  size="small" 
                  title={
                    <Space>
                      <span>Token类型配置</span>
                      {tokenTypeConfigCount > 1 && (
                        <Button
                          type="text"
                          icon={<DeleteOutlined />}
                          onClick={() => removeTokenTypeConfig(index)}
                          danger
                          size="small"
                        />
                      )}
                    </Space>
                  }
                  style={{ marginBottom: '20px' }}
                >
                  <Row gutter={16}>
                    <Col span={12}>
                      <Form.Item
                        name={`tokenType_${index}`}
                        label="Token类型"
                        rules={[{ required: true, message: '请选择Token类型!' }]}
                      >
                        <Select 
                          placeholder="请选择Token类型"
                          onSelect={(value) => {
                            // 如果选择了"自定义"，则显示输入框
                            if (value === 'custom') {
                              forceUpdate(prev => prev + 1);
                            }
                          }}
                        >
                          {presetTokenTypes.map(type => (
                            <Option key={type.value} value={type.value}>{type.label}</Option>
                          ))}
                          <Option value="custom">自定义</Option>
                        </Select>
                      </Form.Item>
                    </Col>
                    <Col span={12}>
                      {/* 自定义Token类型输入框 */}
                      <Form.Item
                        noStyle
                        shouldUpdate={(prevValues, currentValues) => 
                          prevValues[`tokenType_${index}`] !== currentValues[`tokenType_${index}`]
                        }
                      >
                        {({ getFieldValue }) => {
                          const tokenType = getFieldValue(`tokenType_${index}`);
                          return tokenType === 'custom' ? (
                            <Form.Item
                              name={`customTokenType_${index}`}
                              label="自定义Token类型"
                              rules={[{ required: true, message: '请输入自定义Token类型!' }]}
                            >
                              <Input placeholder="输入自定义Token类型" />
                            </Form.Item>
                          ) : null;
                        }}
                      </Form.Item>
                    </Col>
                  </Row>
                  
                  <div style={{ 
                    backgroundColor: '#fafafa', 
                    padding: '12px', 
                    borderRadius: '4px',
                    marginTop: '16px'
                  }}>
                    <div style={{ 
                      display: 'flex', 
                      justifyContent: 'space-between', 
                      alignItems: 'center',
                      marginBottom: '12px'
                    }}>
                      <Text strong>价格阶梯:</Text>
                      <Button 
                        type="dashed" 
                        onClick={() => addTier(index)} 
                        icon={<PlusOutlined />}
                        size="small"
                      >
                        添加阶梯
                      </Button>
                    </div>
                    
                    <Table
                      dataSource={Array.from({ length: currentTierCount }).map((_, tierIdx) => ({ key: tierIdx }))}
                      pagination={false}
                      size="small"
                      columns={[
                        {
                          title: '阶梯',
                          dataIndex: 'key',
                          render: (_, __, tierIdx) => `#${tierIdx + 1}`
                        },
                        {
                          title: '限额 (1K Tokens)',
                          dataIndex: 'limit',
                          render: (_, __, tierIdx) => (
                            <Form.Item
                              name={`limit_${index}_${tierIdx}`}
                              noStyle
                            >
                              <InputNumber 
                                min={-1} 
                                placeholder="输入限额 (-1表示无限制)" 
                                style={{ width: '100%' }}
                                formatter={value => {
                                  if (value === '-1' || value === -1) return '无限制';
                                  if (value) return `${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
                                  return '';
                                }}
                                parser={value => {
                                  if (value === '无限制') return -1;
                                  return value.replace(/,*/g, '');
                                }}
                              />
                            </Form.Item>
                          )
                        },
                        {
                          title: '价格 (¥/1K tokens)',
                          dataIndex: 'price',
                          render: (_, __, tierIdx) => (
                            <Form.Item
                              name={`price_${index}_${tierIdx}`}
                              noStyle
                            >
                              <InputNumber 
                                min={0} 
                                step={0.0001}
                                placeholder="输入价格" 
                                style={{ width: '100%' }}
                                formatter={value => `¥ ${value}`}
                                parser={value => value.replace(/¥\s?|(,*)/g, '')}
                              />
                            </Form.Item>
                          )
                        },
                        {
                          title: '操作',
                          dataIndex: 'actions',
                          render: (_, __, tierIdx) => (
                            currentTierCount > 1 && (
                              <Button
                                type="text"
                                icon={<DeleteOutlined />}
                                onClick={() => removeTier(index, tierIdx)}
                                danger
                                size="small"
                              />
                            )
                          )
                        }
                      ]}
                    />
                  </div>
                </Card>
              );
            })}
            
            <Button 
              type="dashed" 
              onClick={addTokenTypeConfig} 
              icon={<PlusOutlined />}
              style={{ width: '100%', marginBottom: '20px' }}
            >
              添加Token类型配置
            </Button>
            
            <div style={{ 
              backgroundColor: '#fffbe6', 
              padding: '12px', 
              borderRadius: '4px',
              border: '1px solid #ffe58f'
            }}>
              <Space>
                <InfoCircleOutlined style={{ color: '#faad14' }} />
                <Text type="secondary">
                  <Text strong>说明:</Text> 限额单位为1K Tokens，-1表示无限制。价格单位为人民币每1000个Token。
                </Text>
              </Space>
            </div>
          </Form>
        </div>
      )}
    </Modal>
  );
};

export default TokenPricingModal;