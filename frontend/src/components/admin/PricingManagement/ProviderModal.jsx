import React from 'react';
import { Modal, Form, Select, Input, Alert } from 'antd';
import { InfoCircleOutlined } from '@ant-design/icons';

const { Option } = Select;

const ProviderModal = ({ 
  visible, 
  form, 
  providerOptions, 
  editingProvider, 
  onSave, 
  onCancel 
}) => {
  return (
    <Modal
      title={editingProvider ? "编辑提供商" : "添加提供商"}
      open={visible}
      onOk={() => form.submit()}
      onCancel={onCancel}
      width={600}
    >
      <Form form={form} layout="vertical" onFinish={onSave}>
        <Form.Item
          name="providerId"
          label="提供商ID"
          rules={[{ required: true, message: '请输入提供商ID!' }]}
        >
          {editingProvider ? (
            <Input 
              disabled 
              placeholder="提供商ID"
            />
          ) : (
            <Select 
              showSearch 
              placeholder="请选择或输入提供商ID"
              options={providerOptions}
              filterOption={(input, option) =>
                option.label.toLowerCase().indexOf(input.toLowerCase()) >= 0 ||
                option.value.toLowerCase().indexOf(input.toLowerCase()) >= 0
              }
            />
          )}
        </Form.Item>
      </Form>
      
      {!editingProvider && (
        <Alert
          message={
            <div>
              <InfoCircleOutlined /> 提示
              <div style={{ fontSize: '12px', marginTop: '4px' }}>
                可以选择现有提供商或输入新的提供商ID
              </div>
            </div>
          }
          type="info"
          showIcon
          style={{ marginTop: '16px' }}
        />
      )}
    </Modal>
  );
};

export default ProviderModal;