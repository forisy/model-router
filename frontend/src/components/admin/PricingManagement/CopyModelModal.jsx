import React from 'react';
import { Modal, Form, Select, Input, Checkbox, Card, Space, Tag } from 'antd';
import { CopyOutlined, DatabaseOutlined, AppstoreOutlined } from '@ant-design/icons';

const { Option } = Select;

const CopyModelModal = ({ 
  visible, 
  form, 
  selectedProvider,
  sourceModel,
  filteredModelOptions,
  onSave, 
  onCancel
}) => {
  return (
    <Modal
      title={
        <Space>
          <CopyOutlined />
          <span>复制模型组</span>
        </Space>
      }
      open={visible}
      onOk={() => form.submit()}
      onCancel={onCancel}
      width={600}
    >
      <Form form={form} layout="vertical" onFinish={onSave}>
        {sourceModel && (
          <Card size="small" style={{ marginBottom: '20px' }}>
            <Space direction="vertical" style={{ width: '100%' }}>
              <div>
                <DatabaseOutlined style={{ marginRight: '8px', color: '#1890ff' }} />
                <strong>源模型组信息:</strong>
              </div>
              <div style={{ paddingLeft: '24px' }}>
                <p style={{ margin: '4px 0' }}>
                  <AppstoreOutlined style={{ marginRight: '4px' }} />
                  模型组: {sourceModel.group_name}
                </p>
                <p style={{ margin: '4px 0' }}>
                  模型列表: {sourceModel.model_names?.join(', ')}
                </p>
                <p style={{ margin: '4px 0' }}>
                  <Tag color={sourceModel.mode === 'standard' ? 'blue' : 'green'}>
                    {sourceModel.mode === 'standard' ? '标准模式' : '深度思考模式'}
                  </Tag>
                </p>
                <p style={{ margin: '4px 0' }}>
                  <DatabaseOutlined style={{ marginRight: '4px' }} />
                  提供商: {selectedProvider}
                </p>
              </div>
            </Space>
          </Card>
        )}
        
        <Form.Item
          name="groupName"
          label="新模型组名称"
          rules={[{ required: true, message: '请输入新模型组名称!' }]}
        >
          <Input 
            placeholder="请输入新模型组名称"
          />
        </Form.Item>
        
        <Form.Item
          name="modelNames"
          label="模型名称"
          rules={[
            { required: true, message: '请选择模型名称!' },
            {
              validator: (_, value) => {
                if (!value || (Array.isArray(value) && value.length === 0)) {
                  return Promise.reject(new Error('请选择至少一个模型'));
                }
                return Promise.resolve();
              }
            }
          ]}
        >
          <Select
            mode="multiple"
            placeholder="请选择一个或多个模型名称"
            disabled={selectedProvider === 'default'}
            showSearch
            filterOption={(input, option) =>
              option?.children?.toLowerCase().includes(input.toLowerCase())
            }
            style={{ width: '100%' }}
          >
            {filteredModelOptions?.map(model => (
              <Option key={model.value} value={model.value}>
                {model.label}
              </Option>
            ))}
          </Select>
        </Form.Item>
        
        <Form.Item
          name="mode"
          label="模式"
          rules={[{ required: true, message: '请选择模式!' }]}
        >
          <Select placeholder="请选择模式">
            {[
              { value: 'standard', label: '标准模式' },
              { value: 'thinking', label: '深度思考模式' }
            ].map(mode => (
              <Option key={mode.value} value={mode.value}>{mode.label}</Option>
            ))}
          </Select>
        </Form.Item>
        
        <Form.Item
          name="copyPricing"
          label="复制选项"
          initialValue={true}
          valuePropName="checked"
        >
          <Checkbox>复制定价策略</Checkbox>
        </Form.Item>
      </Form>
    </Modal>
  );
};

export default CopyModelModal;