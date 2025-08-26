import React from 'react';
import { Modal, Form, Input, Switch, Collapse, InputNumber, Tooltip, Select } from 'antd';
import { InfoCircleOutlined } from '@ant-design/icons';
import AuthenticationConfig from '../../../pages/AuthenticationConfig';

const { Option } = Select;

const ProviderModal = ({ 
  visible, 
  form, 
  editingProvider, 
  authenticationType,
  onOk, 
  onCancel 
}) => {
  return (
    <Modal
      title={editingProvider ? '编辑提供商' : '添加提供商'}
      open={visible}
      onOk={onOk}
      onCancel={onCancel}
      width={800}
    >
      <Form form={form} layout="vertical">
        <Form.Item
          name="id"
          label="ID"
          rules={[{ required: true, message: '请输入提供商ID!' }]}
        >
          <Input disabled={!!editingProvider} />
        </Form.Item>
        <Form.Item
          name="name"
          label="名称"
          rules={[{ required: true, message: '请输入提供商名称!' }]}
        >
          <Input />
        </Form.Item>

        <Form.Item
          name="api_style"
          label="接口风格"
          rules={[{ required: true, message: '请选择接口风格!' }]}
          initialValue="openai"
        >
          <Select>
            <Option value="openai">OpenAI风格</Option>
            <Option value="anthropic">Anthropic风格</Option>
            <Option value="gemini">Gemini风格</Option>
          </Select>
        </Form.Item>

        <Form.Item
          name="api_base"
          label={
            <span>
              API URL&nbsp;
              <Tooltip title="实际调用时会拼接/chat/completions，例如: https://api.openai.com/v1/chat/completions">
                <InfoCircleOutlined style={{ color: 'rgba(0,0,0,.45)' }} />
              </Tooltip>
            </span>
          }
          rules={[{ required: true, message: '请输入API URL!' }]}
        >
          <Input />
        </Form.Item>
        <Form.Item
          name="method"
          label="Method"
          rules={[{ required: true, message: '请输入Method!' }]}
          initialValue="POST"
        >
          <Input />
        </Form.Item>
        <Form.Item
          name="timeout"
          label="Timeout (秒)"
          initialValue={30}
        >
          <InputNumber min={1} max={300} style={{ width: '100%' }} />
        </Form.Item>
        
        <Collapse 
          ghost
          items={[
            {
              key: 'endpoints',
              label: '端点配置',
              children: (
                <>
                  <Form.Item
                    name={['endpoints', 'create_chat']}
                    label="Chat Completion 端点"
                    initialValue="/v1/chat/completions"
                  >
                    <Input />
                  </Form.Item>
                  <Form.Item
                    name={['endpoints', 'list_models']}
                    label="Models 端点"
                    initialValue="/v1/models"
                  >
                    <Input />
                  </Form.Item>
                </>
              )
            },
            {
              key: 'proxy',
              label: '代理配置',
              children: (
                <>
                  <Form.Item
                    name={['proxy', 'http']}
                    label="HTTP 代理"
                  >
                    <Input placeholder="例如: http://proxy.example.com:8080" />
                  </Form.Item>
                  <Form.Item
                    name={['proxy', 'https']}
                    label="HTTPS 代理"
                  >
                    <Input placeholder="例如: https://proxy.example.com:8080" />
                  </Form.Item>
                </>
              )
            }
          ]}
        />
        
        <AuthenticationConfig authenticationType={authenticationType} />
        <Form.Item
          name="enabled"
          label="启用"
          valuePropName="checked"
          initialValue={true}
        >
          <Switch />
        </Form.Item>
      </Form>
    </Modal>
  );
};

export default ProviderModal;