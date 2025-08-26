import React from 'react';
import { Modal, Form, Select, Input, Spin } from 'antd';

const { Option } = Select;

const ModelModal = ({
  visible,
  form,
  modelOptions,
  filteredModelOptions,
  selectedProvider,
  editingModel,
  onSave,
  onCancel,
  onOpenChange,
  modelsLoading
}) => {
  // 使用过滤后的模型选项，如果为空则使用空数组
  const effectiveModelOptions = filteredModelOptions || [];

  // 处理模型选择变化
  const handleModelChange = (value) => {
    console.log('Model changed in modal to:', value);
    form.setFieldsValue({ modelName: value }); // 设置模型值
  };

  return (
    <Modal
      title={editingModel ? "编辑模型" : "添加模型"}
      open={visible}
      onOk={() => form.submit()} // 点击确定时提交表单
      onCancel={onCancel}
      width={600}
      afterOpenChange={onOpenChange}
    >
      <Form form={form} layout="vertical" onFinish={onSave}>
        <Form.Item
          name="groupName"
          label="模型组名称"
          rules={[{ required: true, message: '请输入模型组名称!' }]}
        >
          <Input placeholder="请输入模型组名称，如：GPT-4 系列" />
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
          {selectedProvider === 'default' ? (
            <Input
              disabled
            />
          ) : (
            <Select
              mode="multiple"
              showSearch
              placeholder="请选择一个或多个模型名称"
              onChange={handleModelChange}
              filterOption={(input, option) =>
                (option.label || '').toLowerCase().indexOf(input.toLowerCase()) >= 0 ||
                (option.value || '').toLowerCase().indexOf(input.toLowerCase()) >= 0
              }
            >
              {effectiveModelOptions.map(option => (
                <Option key={option.value} value={option.value}>{option.label}</Option>
              ))}
            </Select>
          )}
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
      </Form>
    </Modal>
  );
};

export default ModelModal;