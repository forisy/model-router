import React from 'react';
import { Modal, Form, Input, Select, Switch } from 'antd';

const { TextArea } = Input;
const { Option } = Select;

const ApiKeyModal = ({ 
  visible, 
  form, 
  providers, 
  editingKey, 
  onOk, 
  onCancel 
}) => {
  return (
    <Modal
      title={editingKey ? '编辑 API Key' : '添加 API Key'}
      open={visible}
      onOk={onOk}
      onCancel={onCancel}
    >
      <Form form={form} layout="vertical">
        <Form.Item
          name="provider_id"
          label="提供商 ID"
          rules={[{ required: true, message: '请选择提供商 ID!' }]}
        >
          <Select
            placeholder="选择提供商 ID"
            showSearch
            optionFilterProp="children"
            filterOption={(input, option) =>
              (option?.children ?? '').toLowerCase().includes(input.toLowerCase())
            }
          >
            {providers.map(provider => (
              <Option key={provider.id} value={provider.id}>
                {provider.id}{provider.name ? `-${provider.name}` : ''}
              </Option>
            ))}
          </Select>
        </Form.Item>
        <Form.Item
          name="api_key"
          label="API Key"
          rules={[{ required: true, message: '请输入 API Key!' }]}
        >
          <TextArea rows={4} placeholder="支持多行，每行一个或多个 API Key，用逗号或空格分隔" />
        </Form.Item>
        <Form.Item
          name="enabled"
          label="状态"
          valuePropName="checked"
          initialValue={true} // 默认启用
        >
          <Switch checkedChildren="启用" unCheckedChildren="禁用" />
        </Form.Item>
      </Form>
    </Modal>
  );
};

export default ApiKeyModal;