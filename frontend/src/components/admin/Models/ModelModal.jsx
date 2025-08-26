import React from 'react';
import { Modal, Form, Input, Select, Switch } from 'antd';

const { Option } = Select;

const ModelModal = ({ 
  visible, 
  form, 
  providersList, 
  editingModel, 
  onOk, 
  onCancel 
}) => {
  return (
    <Modal
      title={editingModel ? '编辑模型' : '添加模型'}
      open={visible}
      onOk={onOk}
      onCancel={onCancel}
    >
      <Form form={form} layout="vertical">
        <Form.Item
          name="id"
          label="ID"
          rules={[{ required: true, message: '请输入模型ID!' }]}
        >
          <Input disabled={!!editingModel} />
        </Form.Item>
        <Form.Item
          name="name"
          label="名称"
          rules={[{ required: true, message: '请输入模型名称!' }]}
        >
          <Input />
        </Form.Item>
        <Form.Item
          name="provider"
          label="提供商"
          rules={[{ required: true, message: '请选择提供商!' }]}
        >
          <Select placeholder="请选择提供商">
            {providersList.map(provider => (
              <Option key={provider.id} value={provider.id}>
                {provider.name || provider.id}
              </Option>
            ))}
          </Select>
        </Form.Item>
        <Form.Item
          name="max_tokens"
          label="最大Token数"
        >
          <Input type="number" />
        </Form.Item>
        <Form.Item
          name="temperature"
          label="温度"
        >
          <Input type="number" step="0.1" />
        </Form.Item>
        <Form.Item
          name="top_p"
          label="Top P"
        >
          <Input type="number" step="0.1" />
        </Form.Item>
        <Form.Item
          name="stream"
          label="Stream"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
      </Form>
    </Modal>
  );
};

export default ModelModal;