import React from 'react';
import { Form, Input, Select, InputNumber, Collapse } from 'antd';

const { Option } = Select;

const AuthenticationConfig = ({ authenticationType }) => {
  return (
    <>
      <Collapse 
        ghost
        items={[
          {
            key: 'authentication',
            label: '认证配置',
            children: (
              <>
                <Form.Item label="认证类型" name={['authentication', 'type']}>
                  <Select placeholder="请选择认证类型">
                    <Option value="">无</Option>
                    <Option value="apikey">API Key</Option>
                    <Option value="bearer">Bearer Token</Option>
                    <Option value="query_key">Query Parameter Key</Option>
                  </Select>
                </Form.Item>
                {authenticationType === 'apikey' && (
                  <>
                    <Form.Item label="认证头 (API Key)" name={['authentication', 'header']}>
                      <Input placeholder="例如: X-API-Key" />
                    </Form.Item>
                    <Form.Item label="API Key" name={['authentication', 'key']}>
                      <Input.Password placeholder="请输入API Key" />
                    </Form.Item>
                  </>
                )}
                {authenticationType === 'bearer' && (
                  <>
                    <Form.Item label="认证头 (Bearer Token)" name={['authentication', 'header']}>
                      <Input placeholder="例如: Authorization" />
                    </Form.Item>
                    <Form.Item label="Bearer Token" name={['authentication', 'token']}>
                      <Input.Password placeholder="请输入Bearer Token" />
                    </Form.Item>
                  </>
                )}
                {authenticationType === 'query_key' && (
                  <>
                    <Form.Item label="查询参数名" name={['authentication', 'query_param']}>
                      <Input placeholder="例如: key" />
                    </Form.Item>
                    <Form.Item label="API Key" name={['authentication', 'key']}>
                      <Input.Password placeholder="请输入API Key" />
                    </Form.Item>
                  </>
                )}
              </>
            )
          }
        ]}
      />
    </>
  );
};

export default AuthenticationConfig;