import React, { useState } from 'react';
import { Button, Form, message } from 'antd';
import ApiKeysTable from '../components/admin/ApiKeys/ApiKeysTable';
import ApiKeyModal from '../components/admin/ApiKeys/ApiKeyModal';
import ImportModal from '../components/admin/ApiKeys/ImportModal';
import { useApiKeyPools, useProviders, useDeleteApiKey, useSaveApiKey, useToggleApiKey } from '../components/admin/ApiKeys/useApiKeyPools';
import PageContainer from '../components/admin/PageContainer';

const ApiKeyPoolsConfig = () => {
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [editingKey, setEditingKey] = useState(null);
  const [isImportModalVisible, setIsImportModalVisible] = useState(false);
  const [fileList, setFileList] = useState([]);
  const [form] = Form.useForm();
  const [importForm] = Form.useForm();
  
  const { data: apiKeyPools = [], isLoading, refetch } = useApiKeyPools();
  const { data: providers = [], isLoading: providersLoading } = useProviders();
  
  // 使用新的 mutation hooks
  const { mutate: deleteApiKey } = useDeleteApiKey();
  const { mutate: saveApiKey } = useSaveApiKey();
  const { mutate: toggleApiKey } = useToggleApiKey();

  const handleAdd = () => {
    setEditingKey(null);
    form.resetFields();
    setIsModalVisible(true);
  };

  const handleEdit = (record) => {
    setEditingKey(record.id);
    form.setFieldsValue({
      ...record,
      enabled: record.enabled !== undefined ? record.enabled : true // 确保 enabled 字段被正确设置
    });
    setIsModalVisible(true);
  };

  const handleOk = async () => {
    try {
      const values = await form.validateFields();
      saveApiKey({ values, editingKey }, {
        onSuccess: () => {
          setIsModalVisible(false);
        }
      });
    } catch (error) {
      console.error("操作失败:", error);
      message.error(`操作失败: ${error.message}`);
    }
  };

  const handleCancel = () => {
    setIsModalVisible(false);
  };

  const handleImportFromFile = () => {
    setIsImportModalVisible(true);
    importForm.resetFields();
    setFileList([]);
  };

  const handleImportModalCancel = () => {
    setIsImportModalVisible(false);
    setFileList([]);
  };

  const handleFileChange = ({ fileList: newFileList }) => {
    setFileList(newFileList);
  };

  const handleImportConfirm = async () => {
    try {
      const values = await importForm.validateFields();
      const providerId = values.provider_id;

      if (fileList.length === 0) {
        message.error('请选择一个文件进行导入！');
        return;
      }

      const file = fileList[0].originFileObj;
      const reader = new FileReader();

      reader.onload = async (e) => {
        try {
          const content = e.target.result;
          let apiKeysToImport = [];

          if (file.type === 'application/json') {
            const parsedContent = JSON.parse(content);
            if (!Array.isArray(parsedContent)) {
              message.error('JSON 文件内容格式不正确，应为 JSON 数组。');
              return;
            }
            apiKeysToImport = parsedContent.map(keyData => ({
              provider_id: providerId,
              api_key: keyData.api_key || keyData.key, // 兼容不同字段名
              enabled: keyData.enabled !== undefined ? keyData.enabled : true // 默认启用
            }));
          } else if (file.type === 'text/plain') {
            const lines = content.split(/\r?\n/).filter(line => line.trim() !== '');
            lines.forEach(line => {
              const keysInLine = line.split(/[,\s]+/).filter(key => key.trim() !== '');
              keysInLine.forEach(key => {
                apiKeysToImport.push({
                  provider_id: providerId,
                  api_key: key,
                  enabled: true // 文本文件导入的 API Key 默认启用
                });
              });
            });
          } else {
            message.error('不支持的文件类型。请选择 JSON 或文本文件。');
            return;
          }

          // 过滤掉无效的 API Key 条目
          const validApiKeysToImport = apiKeysToImport.filter(keyData => {
            if (!keyData.provider_id || !keyData.api_key) {
              message.warn(`跳过无效的 API Key 条目: ${JSON.stringify(keyData)}`);
              return false;
            }
            return true;
          });

          if (validApiKeysToImport.length === 0) {
            message.info('没有有效的 API Keys 可供导入。');
            setIsImportModalVisible(false);
            setFileList([]);
            return;
          }

          // 批量发送 API Keys 到后端
          await fetch('/api/admin/api_key_pools/batch', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              provider_id: providerId,
              api_keys: validApiKeysToImport.map(item => ({
                api_key: item.api_key,
                enabled: item.enabled
              }))
            }),
          });

          message.success('API Keys 导入成功！');
          setIsImportModalVisible(false);
          setFileList([]);
          refetch();
        } catch (error) {
          console.error('导入失败:', error);
          message.error(`导入失败: ${error.message}`);
        }
      };

      reader.readAsText(file);
    } catch (error) {
      console.error('验证失败:', error);
      message.error(`请选择提供商 ID 和文件！`);
    }
  };

  const handleDeleteApiKey = async (keyId) => {
    deleteApiKey(keyId, {
      onSuccess: () => {
        // Refresh the API keys list
        refetch();
      }
    });
  };

  const handleToggleEnabled = async (id, enabled) => {
    toggleApiKey({ id, enabled }, {
      onSuccess: () => {
        // Refresh the API keys list
        refetch();
      }
    });
  };

  return (
    <PageContainer 
      title="密钥池管理"
      extra={
        <div style={{ display: 'flex', gap: 8 }}>
          <Button type="primary" onClick={handleAdd}>
            添加 API Key
          </Button>
          <Button onClick={handleImportFromFile}>从文件导入</Button>
        </div>
      }
    >
      <ApiKeysTable
        apiKeyPools={apiKeyPools}
        loading={isLoading}
        onEdit={handleEdit}
        onDelete={handleDeleteApiKey}
        onToggleEnabled={handleToggleEnabled}
      />

      <ApiKeyModal
        visible={isModalVisible}
        form={form}
        providers={providers}
        editingKey={editingKey}
        onOk={handleOk}
        onCancel={handleCancel}
      />

      <ImportModal
        visible={isImportModalVisible}
        form={importForm}
        providers={providers}
        fileList={fileList}
        onOk={handleImportConfirm}
        onCancel={handleImportModalCancel}
        onFileChange={handleFileChange}
      />
    </PageContainer>
  );
};

export default ApiKeyPoolsConfig;