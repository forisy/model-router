import React from 'react';
import { Modal, Form, Select, Upload, Button, Typography } from 'antd';
import { UploadOutlined } from '@ant-design/icons';

const { Option } = Select;
const { Text } = Typography;

const ImportModal = ({ 
  visible, 
  form, 
  providers, 
  fileList, 
  onOk, 
  onCancel, 
  onFileChange 
}) => {
  return (
    <Modal
      title="从文件导入 API Keys"
      open={visible}
      onOk={onOk}
      onCancel={onCancel}
      okText="导入"
      cancelText="取消"
    >
      <Form layout="vertical" form={form}>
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
          name="file"
          label="选择文件"
          rules={[{ required: true, message: '请选择一个文件进行导入！' }]}
        >
          <Upload
            beforeUpload={() => false} // Prevent automatic upload
            onRemove={(file) => {
              const index = fileList.indexOf(file);
              const newFileList = fileList.slice();
              newFileList.splice(index, 1);
              onFileChange({ fileList: newFileList });
              return true;
            }}
            fileList={fileList}
            onChange={onFileChange}
            accept=".txt,.json"
            maxCount={1}
          >
            <Button icon={<UploadOutlined />}>选择文件</Button>
          </Upload>
        </Form.Item>
      </Form>
      <Text type="secondary" style={{ marginTop: 10, display: 'block' }}>
        请选择一个文本文件或 JSON 文件，文本文件每行一个 API Key，JSON 文件内容应为 API Key 对象的数组，例如：
      </Text>
      <pre style={{ background: '#f0f0f0', padding: '10px', borderRadius: '4px', whiteSpace: 'pre-wrap' }}>
        {`文本文件示例:
key1
key2,key3
key4 key5

JSON 文件示例:
[
  {
    "provider_id": "provider1",
    "api_key": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "enabled": true
  },
  {
    "provider_id": "provider1",
    "api_key": "sk-yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy",
    "enabled": false
  }
]`}
      </pre>
    </Modal>
  );
};

export default ImportModal;