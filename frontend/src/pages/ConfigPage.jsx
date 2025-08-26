import React, { useState } from 'react';
import { Button, Form, message, Spin } from 'antd';
import ProvidersTable from '../components/admin/Config/ProvidersTable';
import ProviderModal from '../components/admin/Config/ProviderModal';
import { useProviders, useCreateProvider, useUpdateProvider, useDeleteProvider } from '../components/admin/Config/useProviders';
import { useModelSync } from '../components/admin/Config/useModelSync';
import PageContainer from '../components/admin/PageContainer';

const ConfigPage = () => {
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [editingProvider, setEditingProvider] = useState(null);
  const [form] = Form.useForm();
  const authenticationType = Form.useWatch(['authentication', 'type'], form);
  
  const { data: providers = [], isLoading, refetch } = useProviders();
  const { mutateAsync: createProvider } = useCreateProvider();
  const { mutateAsync: updateProvider } = useUpdateProvider();
  const { mutateAsync: deleteProvider } = useDeleteProvider();
  const { mutateAsync: syncModels, isPending: isSyncing } = useModelSync();

  const handleAdd = () => {
    setEditingProvider(null);
    form.resetFields();
    setIsModalVisible(true);
  };

  const handleEdit = (record) => {
    setEditingProvider(record);
    form.setFieldsValue(record);
    setIsModalVisible(true);
  };

  const handleDelete = async (providerId) => {
    try {
      await deleteProvider(providerId);
      message.success(`提供商 ${providerId} 删除成功！`);
      refetch(); // Refresh the providers list
    } catch (error) {
      message.error(`删除提供商失败: ${error.message || '未知错误'}`);
    }
  };

  const handleOk = async () => {
    try {
      const values = await form.validateFields();
      if (editingProvider) {
        // 更新提供商
        await updateProvider({ id: editingProvider.id, data: values });
        message.success('提供商更新成功！');
      } else {
        // 添加提供商
        await createProvider(values);
        message.success('提供商添加成功！');
      }
      setIsModalVisible(false);
      refetch(); // Refresh the providers list
    } catch (error) {
      message.error(`操作失败: ${error.message || '未知错误'}`);
    }
  };

  const handleCancel = () => {
    setIsModalVisible(false);
  };

  const handleToggleEnabled = async (id, enabled) => {
    try {
      // 首先获取当前提供商的完整数据
      const currentProvider = providers.find(provider => provider.id === id);
      if (!currentProvider) {
        message.error('未找到提供商信息');
        return;
      }
      
      // 创建更新数据，包含所有字段
      const updateData = {
        ...currentProvider,
        enabled: enabled
      };
      
      // 更新提供商
      await updateProvider({ id, data: updateData });
      message.success(`提供商 ${id} ${enabled ? '启用' : '禁用'}成功！`);
      refetch(); // Refresh the providers list
    } catch (error) {
      message.error(`更新提供商状态失败: ${error.message || '未知错误'}`);
    }
  };

  const handleSyncModels = async () => {
    try {
      await syncModels();
      refetch(); // Refresh the providers list
    } catch (error) {
      // 错误处理已经在 useModelSync 中完成
      console.error("模型同步失败:", error);
    }
  };

  // 处理加载状态
  if (isLoading) {
    return (
      <PageContainer title="提供商配置">
        <div style={{ textAlign: 'center', padding: '50px' }}>
          <Spin size="large" />
          <div style={{ marginTop: 16 }}>加载中...</div>
        </div>
      </PageContainer>
    );
  }

  return (
    <PageContainer 
      title="提供商配置"
      extra={
        <div style={{ display: 'flex', gap: 8 }}>
          <Button type="primary" onClick={handleAdd}>
            添加提供商
          </Button>
          <Button 
            type="default" 
            onClick={handleSyncModels}
            loading={isSyncing}
          >
            同步模型
          </Button>
        </div>
      }
    >
      <ProvidersTable
        providers={providers}
        loading={isLoading}
        onEdit={handleEdit}
        onDelete={handleDelete}
        onToggleEnabled={handleToggleEnabled}
      />

      <ProviderModal
        visible={isModalVisible}
        form={form}
        editingProvider={editingProvider}
        authenticationType={authenticationType}
        onOk={handleOk}
        onCancel={handleCancel}
      />
    </PageContainer>
  );
};

export default ConfigPage;