import React, { useEffect, useState } from 'react';
import { 
  Card, 
  Form, 
  Input, 
  InputNumber, 
  Select, 
  Button,
  Space,
  Spin,
  message,
  Collapse
} from 'antd';
import { CalculatorOutlined, PlusOutlined, MinusOutlined } from '@ant-design/icons';

const { Option } = Select;

const PricingCalculatorForm = ({ form, onFinish, loading, providersList, modelsList, fetchProvidersList, onProviderChange, providersLoading, modelsLoading }) => {
  const [selectedProvider, setSelectedProvider] = useState(null);
  const [tokenTypes, setTokenTypes] = useState([
    { name: 'prompt', label: 'Prompt Tokens' },
    { name: 'completion', label: 'Completion Tokens' },
    { name: 'cached', label: 'Cached Tokens' },
    { name: 'audio', label: 'Audio Tokens' }
  ]);
  const [customTokenTypes, setCustomTokenTypes] = useState([]);

  // 组件挂载时获取提供商列表
  useEffect(() => {
    fetchProvidersList();
  }, [fetchProvidersList]);

  // 当选择的提供商改变时，获取对应的模型列表
  const handleProviderChange = (value) => {
    console.log('Provider changed to:', value);
    setSelectedProvider(value);
    form.setFieldsValue({ providerId: value, modelName: undefined }); // 设置提供商值并清空模型选择
    // 通知父组件提供商已更改
    if (onProviderChange) {
      onProviderChange(value);
    }
  };

  // 处理模型选择变化
  const handleModelChange = (value) => {
    console.log('Model changed to:', value);
    form.setFieldsValue({ modelName: value }); // 设置模型值
  };

  // 添加自定义token类型
  const addCustomTokenType = () => {
    const newType = `custom_${Date.now()}`;
    const newTokenType = { name: newType, label: '自定义Token类型' };
    setCustomTokenTypes([...customTokenTypes, newTokenType]);
    setTokenTypes([...tokenTypes, newTokenType]);
  };

  // 移除自定义token类型
  const removeCustomTokenType = (index) => {
    const updatedCustomTypes = [...customTokenTypes];
    updatedCustomTypes.splice(index, 1);
    setCustomTokenTypes(updatedCustomTypes);
    
    const updatedTokenTypes = [...tokenTypes];
    updatedTokenTypes.splice(tokenTypes.findIndex(t => t.name === customTokenTypes[index].name), 1);
    setTokenTypes(updatedTokenTypes);
  };

  // 更新自定义token类型名称
  const updateCustomTokenType = (index, field, value) => {
    const updatedCustomTypes = [...customTokenTypes];
    updatedCustomTypes[index][field] = value;
    setCustomTokenTypes(updatedCustomTypes);
    
    const updatedTokenTypes = [...tokenTypes];
    const tokenTypeIndex = tokenTypes.findIndex(t => t.name === customTokenTypes[index].name);
    updatedTokenTypes[tokenTypeIndex][field] = value;
    setTokenTypes(updatedTokenTypes);
  };

  // 处理表单提交
  const handleFinish = async (values) => {
    // 添加调试日志
    console.log('Form values on submit:', values);
    
    // 手动触发表单验证
    try {
      await form.validateFields();
      console.log('Form validation passed');
      
      // 验证必填字段
      if (!values.providerId) {
        message.error('请选择提供商');
        return;
      }
      
      if (!values.modelName) {
        message.error('请选择模型');
        return;
      }
      
      if (!values.mode) {
        message.error('请选择模式');
        return;
      }
      
      // 如果所有验证都通过，则调用 onFinish
      onFinish(values);
    } catch (error) {
      console.log('Form validation failed:', error);
      // 检查具体哪些字段验证失败
      if (error.errorFields) {
        const errorMessages = error.errorFields.map(field => field.errors.join(', ')).join('; ');
        message.error(`表单验证失败: ${errorMessages}`);
      } else {
        message.error('请检查表单填写是否正确');
      }
    }
  };

  // 处理表单提交失败
  const handleFinishFailed = (errorInfo) => {
    console.log('Form submission failed:', errorInfo);
    const errorMessages = errorInfo.errorFields.map(field => field.errors.join(', ')).join('; ');
    message.error(`表单验证失败: ${errorMessages}`);
  };

  return (
    <Card title="成本计算">
      <Form
        form={form}
        layout="vertical"
        onFinish={handleFinish}
        onFinishFailed={handleFinishFailed}
      >
        <Form.Item
          name="providerId"
          label="提供商"
          rules={[{ required: true, message: '请选择提供商!' }]}
        >
          <Spin spinning={providersLoading}>
            <Select 
              placeholder="请选择提供商" 
              onChange={handleProviderChange}
              showSearch
              optionFilterProp="children"
              filterOption={(input, option) =>
                (option.children || '').toLowerCase().indexOf(input.toLowerCase()) >= 0
              }
            >
              {providersList
                .filter(provider => provider.id) // 过滤掉没有有效 id 的提供商
                .map(provider => (
                  <Option key={provider.id} value={provider.id}>
                    {provider.name || provider.id}
                  </Option>
                ))}
            </Select>
          </Spin>
        </Form.Item>
        
        <Form.Item
          name="modelName"
          label="模型"
          rules={[{ required: true, message: '请选择模型!' }]}
        >
          <Spin spinning={modelsLoading}>
            <Select 
              placeholder="请选择模型" 
              onChange={handleModelChange}
              showSearch
              optionFilterProp="children"
              filterOption={(input, option) =>
                (option.children || '').toLowerCase().indexOf(input.toLowerCase()) >= 0
              }
              disabled={!selectedProvider} // 在没有选择提供商时禁用模型选择
            >
              {modelsList
                .filter(model => model.id) // 过滤掉没有有效 id 的模型
                .map(model => (
                  <Option key={model.id} value={model.id}>
                    {model.name || model.id}
                  </Option>
                ))}
            </Select>
          </Spin>
        </Form.Item>
        
        <Form.Item
          name="mode"
          label="模式"
          rules={[{ required: true, message: '请选择模式!' }]}
        >
          <Select placeholder="请选择模式">
            <Option value="standard">标准模式</Option>
            <Option value="thinking">深度思考模式</Option>
          </Select>
        </Form.Item>
        
        <Collapse 
          defaultActiveKey={['1']} 
          style={{ marginBottom: 16 }}
          items={[
            {
              key: '1',
              label: 'Token使用详情',
              children: (
                <>
                  {tokenTypes.map((tokenType, index) => (
                    <Form.Item
                      key={tokenType.name}
                      name={`${tokenType.name}Tokens`}
                      label={`${tokenType.label}数量`}
                      rules={[
                        {
                          validator: (_, value) => {
                            if (value === undefined || value === null || value === '') {
                              return Promise.resolve();
                            }
                            if (isNaN(value)) {
                              return Promise.reject(new Error('请输入有效数字'));
                            }
                            if (value < 0) {
                              return Promise.reject(new Error('数量不能为负数'));
                            }
                            return Promise.resolve();
                          }
                        }
                      ]}
                    >
                      <InputNumber 
                        min={0} 
                        placeholder={`输入${tokenType.label}数`} 
                        style={{ width: '100%' }}
                  formatter={value => `${value}`.replace(/\B(?=(\d{3})+(?!\\d))/g, ',')}
                        parser={value => value.replace(/\$\s?|(,*)/g, '')}
                      />
                    </Form.Item>
                  ))}
                  
                  {customTokenTypes.map((tokenType, index) => (
                    <div key={tokenType.name} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                      <Form.Item
                        name={`${tokenType.name}Label`}
                        noStyle
                        initialValue={tokenType.label}
                      >
                        <Input 
                          placeholder="Token类型名称"
                          onChange={(e) => updateCustomTokenType(index, 'label', e.target.value)}
                        />
                      </Form.Item>
                      <Form.Item
                        name={`${tokenType.name}Tokens`}
                        noStyle
                        rules={[
                          {
                            validator: (_, value) => {
                              if (value === undefined || value === null || value === '') {
                                return Promise.resolve();
                              }
                              if (isNaN(value)) {
                                return Promise.reject(new Error('请输入有效数字'));
                              }
                              if (value < 0) {
                                return Promise.reject(new Error('数量不能为负数'));
                              }
                              return Promise.resolve();
                            }
                          }
                        ]}
                      >
                        <InputNumber 
                          min={0} 
                          placeholder="数量" 
                          style={{ flex: 1 }}
                          formatter={value => `${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
                          parser={value => value.replace(/\$\s?|(,*)/g, '')}
                        />
                      </Form.Item>
                      <Button 
                        icon={<MinusOutlined />} 
                        onClick={() => removeCustomTokenType(index)}
                        danger
                      />
                    </div>
                  ))}
                  
                  <Button 
                    type="dashed" 
                    onClick={addCustomTokenType} 
                    icon={<PlusOutlined />}
                    style={{ width: '100%' }}
                  >
                    添加自定义Token类型
                  </Button>
                </>
              )
            }
          ]}
        />
        
        <Form.Item>
          <Button 
            type="primary" 
            htmlType="submit" 
            loading={loading}
            icon={<CalculatorOutlined />}
          >
            计算成本
          </Button>
          <div style={{ marginTop: 8 }}>
            <span style={{ fontSize: '12px', color: '#888' }}>
              注意：成本计算基于pricing.json中的成本策略配置，价格单位为人民币
            </span>
          </div>
        </Form.Item>
      </Form>
    </Card>
  );
};

export default PricingCalculatorForm;