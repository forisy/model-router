import React, { useState, useEffect } from 'react';
import { Form, App, Alert, Typography, Space } from 'antd';
import ProviderList from '../components/admin/PricingManagement/ProviderList';
import ProviderModal from '../components/admin/PricingManagement/ProviderModal';
import ModelModal from '../components/admin/PricingManagement/ModelModal';
import CopyModelModal from '../components/admin/PricingManagement/CopyModelModal';
import TokenPricingModal from '../components/admin/PricingManagement/TokenPricingModal';
import { usePricingConfig, useProviderAndModelOptions } from '../components/admin/PricingManagement/usePricingManagement';
import { api } from '../utils/apiClient';
import PageContainer from '../components/admin/PageContainer';
import { PlusOutlined, ReloadOutlined, InfoCircleOutlined } from '@ant-design/icons';
import { Button } from 'antd';

const { Title, Text } = Typography;

const PricingManagementPage = () => {
  const { message } = App.useApp();
  const [selectedProvider, setSelectedProvider] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0); // 用于强制刷新的key
  
  const { pricingConfig, loading, fetchPricingConfig, savePricingConfig } = usePricingConfig(message);
  const { providerOptions, modelOptions, filteredModelOptions, modelsLoading, fetchProviderAndModelOptions } = useProviderAndModelOptions(selectedProvider);
  
  const [isProviderModalVisible, setIsProviderModalVisible] = useState(false);
  const [isModelModalVisible, setIsModelModalVisible] = useState(false);
  const [isCopyModelModalVisible, setIsCopyModelModalVisible] = useState(false);
  const [isTokenPricingModalVisible, setIsTokenPricingModalVisible] = useState(false);
  const [editingProvider, setEditingProvider] = useState(null);
  const [editingModel, setEditingModel] = useState(null);
  const [selectedModel, setSelectedModel] = useState(null);
  const [sourceModelForCopy, setSourceModelForCopy] = useState(null);
  
  const [form] = Form.useForm();
  const [modelForm] = Form.useForm();
  const [copyModelForm] = Form.useForm();
  const [tokenPricingForm] = Form.useForm();

  // 添加键盘快捷键支持
  useEffect(() => {
    const handleKeyDown = (event) => {
      // 检查是否按下了 Ctrl + Shift + R 刷新页面（避免与浏览器刷新冲突）
      if (event.ctrlKey && event.shiftKey && event.key === 'R') {
        event.preventDefault();
        handleRefresh();
      }
      
      // 检查是否按下了 Alt + N 添加提供商（避免与浏览器新建窗口冲突）
      if (event.altKey && event.key === 'n') {
        event.preventDefault();
        handleAddProvider();
      }
    };

    // 添加事件监听器
    document.addEventListener('keydown', handleKeyDown);
    
    // 清理事件监听器
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  // 处理提供商编辑
  const handleEditProvider = (providerId) => {
    setEditingProvider(providerId);
    form.setFieldsValue({
      providerId: providerId
    });
    setIsProviderModalVisible(true);
  };

  // 处理模型组编辑
  const handleEditModel = (providerId, modelGroup) => {
    console.log('Editing model group for provider:', providerId);
    setSelectedProvider(providerId);
    setEditingModel(modelGroup);
    setIsModelModalVisible(true);
    
    // 设置表单默认值 - 模型组编辑
    modelForm.setFieldsValue({
      groupName: modelGroup.group_name,
      modelNames: modelGroup.model_names, // 始终为数组
      mode: modelGroup.mode
    });
  };

  // 处理Token成本策略编辑
  const handleEditTokenPricing = (providerId, modelGroup) => {
    console.log('Editing token pricing for provider:', providerId);
    setSelectedProvider(providerId);
    setSelectedModel(modelGroup);
    setIsTokenPricingModalVisible(true);
    
    // 设置表单默认值
    setTimeout(() => {
      const initialValues = {};
      modelGroup.token_pricing.forEach((pricing, index) => {
        initialValues[`tokenType_${index}`] = pricing.token_type;
        pricing.tiers.forEach((tier, tierIndex) => {
          initialValues[`limit_${index}_${tierIndex}`] = tier.limit;
          initialValues[`price_${index}_${tierIndex}`] = tier.price_per_1k;
        });
      });
      
      tokenPricingForm.setFieldsValue(initialValues);
    }, 100);
  };

  // 处理模型组复制
  const handleCopyModel = (providerId, modelGroup) => {
    console.log('Copying model for provider:', providerId);
    setSelectedProvider(providerId);
    setSourceModelForCopy(modelGroup);
    setIsCopyModelModalVisible(true);
    
    // 设置表单默认值
    copyModelForm.setFieldsValue({
      modelName: `${modelGroup.group_name}_copy`,
      mode: modelGroup.mode,
      copyPricing: true
    });
  };

  // 添加新提供商
  const handleAddProvider = () => {
    setEditingProvider(null);
    form.resetFields();
    setIsProviderModalVisible(true);
  };

  // 保存提供商
  const handleSaveProvider = async () => {
    try {
      const values = await form.validateFields();
      
      const newConfig = { ...pricingConfig };
      if (!newConfig.providers) {
        newConfig.providers = {};
      }
      
      const providerId = values.providerId || `new_provider_${Date.now()}`;
      if (!newConfig.providers[providerId]) {
        newConfig.providers[providerId] = { models: [] };
      }
      
      const success = await savePricingConfig(newConfig);
      if (success) {
        setIsProviderModalVisible(false);
        form.resetFields();
      }
    } catch (errorInfo) {
      console.log('验证失败:', errorInfo);
      message.error('请检查表单填写是否正确');
    }
  };

  // 删除提供商
  const handleDeleteProvider = async (providerId) => {
    // 不允许删除默认提供商
    if (providerId === "default") {
      message.warning('不允许删除默认提供商');
      return;
    }
    
    try {
      const response = await api.deleteProviderPricing(providerId);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete provider pricing');
      }
      
      // 重新获取定价配置
      await fetchPricingConfig();
      message.success(`提供商 ${providerId} 删除成功`);
    } catch (error) {
      console.error('删除提供商失败:', error);
      message.error(`删除提供商失败: ${error.message}`);
    }
  };

  // 添加新模型
  const handleAddModel = (providerId) => {
    console.log('Adding model for provider:', providerId);
    setSelectedProvider(providerId);
    setEditingModel(null);
    setIsModelModalVisible(true);
    // 重置表单并设置初始值
    modelForm.resetFields();
    // 如果是"默认"提供商，设置模型名称为"default"
    if (providerId === 'default') {
      setTimeout(() => {
        modelForm.setFieldsValue({ modelName: ['default'] }); // 新增模式下使用数组格式支持多选
      }, 0);
    }
  };

  // 保存模型组
  const handleSaveModel = async () => {
    try {
      const values = await modelForm.validateFields();
      
      const newConfig = { ...pricingConfig };
      if (!newConfig.providers[selectedProvider]) {
        newConfig.providers[selectedProvider] = { models: [] };
      }
      
      // 定义默认的token类型和定价
      const defaultTokenTypes = [
        { token_type: 'prompt', tiers: [{ limit: -1, price_per_1k: 0.00 }] },
        { token_type: 'completion', tiers: [{ limit: -1, price_per_1k: 0.00 }] },
        { token_type: 'cached', tiers: [{ limit: -1, price_per_1k: 0.00 }] },
        { token_type: 'audio', tiers: [{ limit: -1, price_per_1k: 0.00 }] }
      ];
      
      // 构建模型组对象
      const modelGroup = {
        group_name: values.groupName,
        model_names: values.modelNames, // 始终为数组
        mode: values.mode,
        token_pricing: defaultTokenTypes
      };
      
      // 如果是编辑现有模型组，则替换；否则添加新模型组
      if (editingModel) {
        const modelIndex = newConfig.providers[selectedProvider].models.findIndex(
          m => m.group_name === editingModel.group_name && m.mode === editingModel.mode
        );
        if (modelIndex !== -1) {
          // 替换模型组
          newConfig.providers[selectedProvider].models[modelIndex] = modelGroup;
        }
      } else {
        // 添加新模型组
        newConfig.providers[selectedProvider].models.push(modelGroup);
      }
      
      const success = await savePricingConfig(newConfig);
      if (success) {
        setIsModelModalVisible(false);
        modelForm.resetFields();
        setEditingModel(null);
        // 确保数据已更新后再继续
        await fetchPricingConfig();
      }
    } catch (errorInfo) {
      console.log('验证失败:', errorInfo);
      message.error('请检查表单填写是否正确');
    }
  };

  // 删除模型组
  const handleDeleteModel = async (providerId, modelGroup) => {
    try {
      const newConfig = { ...pricingConfig };
      newConfig.providers[providerId].models = newConfig.providers[providerId].models.filter(
        m => !(m.group_name === modelGroup.group_name && m.mode === modelGroup.mode)
      );
      
      const success = await savePricingConfig(newConfig);
      if (success) {
        message.success('模型组删除成功');
        // 使用与刷新按钮相同的逻辑来更新数据
        handleRefresh();
        // 强制刷新页面以确保所有组件都更新
        setTimeout(() => {
          setRefreshKey(prev => prev + 1);
        }, 100);
      }
    } catch (error) {
      console.error('删除模型组失败:', error);
      message.error(`删除模型组失败: ${error.message}`);
    }
  };

  // 保存Token成本策略
  const handleSaveTokenPricing = async () => {
    try {
      const values = await tokenPricingForm.validateFields();
      
      const newConfig = { ...pricingConfig };
      const modelIndex = newConfig.providers[selectedProvider].models.findIndex(
        m => m.group_name === selectedModel.group_name && m.mode === selectedModel.mode
      );
      
      if (modelIndex !== -1) {
        // 构建新的token成本策略
        const tokenPricing = [];
        
        // 遍历表单中的token类型
        Object.keys(values).forEach(key => {
          if (key.startsWith('tokenType_')) {
            const index = parseInt(key.split('_')[1]);
            let tokenType = values[key];
            
            // 如果是自定义token类型，使用自定义输入的值
            if (tokenType === 'custom') {
              tokenType = values[`customTokenType_${index}`] || 'custom';
            }
            
            // 查找对应的价格阶梯
            const tiers = [];
            Object.keys(values).forEach(tierKey => {
              if (tierKey.startsWith(`limit_${index}_`)) {
                const tierIndex = parseInt(tierKey.split('_')[2]);
                const limit = values[tierKey];
                const price = values[`price_${index}_${tierIndex}`];
                
                if (limit !== undefined && price !== undefined) {
                  tiers.push({
                    limit: limit,
                    price_per_1k: price
                  });
                }
              }
            });
            
            tokenPricing.push({
              token_type: tokenType,
              tiers: tiers
            });
          }
        });
        
        newConfig.providers[selectedProvider].models[modelIndex].token_pricing = tokenPricing;
        
        const success = await savePricingConfig(newConfig);
        if (success) {
          setIsTokenPricingModalVisible(false);
          tokenPricingForm.resetFields();
          setSelectedModel(null); // 清除选中的模型
        }
      }
    } catch (errorInfo) {
      console.log('验证失败:', errorInfo);
      message.error('请检查表单填写是否正确');
    }
  };

  // 保存复制的模型组
  const handleSaveCopyModel = async () => {
    try {
      const values = await copyModelForm.validateFields();
      
      const newConfig = { ...pricingConfig };
      if (!newConfig.providers[selectedProvider]) {
        newConfig.providers[selectedProvider] = { models: [] };
      }
      
      // 定义默认的token类型和定价
      const defaultTokenTypes = [
        { token_type: 'prompt', tiers: [{ limit: -1, price_per_1k: 0.00 }] },
        { token_type: 'completion', tiers: [{ limit: -1, price_per_1k: 0.00 }] },
        { token_type: 'cached', tiers: [{ limit: -1, price_per_1k: 0.00 }] },
        { token_type: 'audio', tiers: [{ limit: -1, price_per_1k: 0.00 }] }
      ];
      
      // 构建新模型组对象
      let newModelGroupObj;
      
      if (values.copyPricing && sourceModelForCopy) {
        // 复制源模型组的所有数据，包括定价策略
        newModelGroupObj = {
          ...sourceModelForCopy,
          group_name: values.groupName,
          model_names: values.modelNames,
          mode: values.mode
        };
      } else if (sourceModelForCopy) {
        // 只复制模型组基本信息，使用默认定价策略
        newModelGroupObj = {
          group_name: values.groupName,
          model_names: values.modelNames,
          mode: values.mode,
          token_pricing: defaultTokenTypes
        };
      } else {
        // 创建全新的模型组
        newModelGroupObj = {
          group_name: values.groupName,
          model_names: values.modelNames,
          mode: values.mode,
          token_pricing: defaultTokenTypes
        };
      }
      
      // 添加新模型组到提供商
      newConfig.providers[selectedProvider].models.push(newModelGroupObj);
      
      const success = await savePricingConfig(newConfig);
      if (success) {
        setIsCopyModelModalVisible(false);
        copyModelForm.resetFields();
        setSourceModelForCopy(null);
        // 确保数据已更新后再继续
        await fetchPricingConfig();
      }
    } catch (errorInfo) {
      console.log('验证失败:', errorInfo);
      message.error('请检查表单填写是否正确');
    }
  };

  // const handleModelModalOpenChange = (open) => {
  //   if (open && selectedProvider) {
  //     // 当模态框打开时，更新过滤的模型选项
  //     // 不再需要手动调用 filterModelOptionsByProvider，因为 useProviderAndModelOptions hook 会自动处理
  //   }
  // };

  const handleRefresh = () => {
    console.log('Refreshing data...');
    fetchPricingConfig();
    fetchProviderAndModelOptions();
  };

  return (
    <PageContainer
      title="成本策略管理"
      extra={
        <Space>
          <Button
            icon={<PlusOutlined />}
            onClick={handleAddProvider}
            type="primary"
          >
            添加提供商 (Alt+N)
          </Button>
          <Button
            icon={<ReloadOutlined />}
            onClick={handleRefresh}
          >
            刷新 (Ctrl+Shift+R)
          </Button>
        </Space>
      }
    >
      <Alert
        message={
          <Space>
            <InfoCircleOutlined />
            <span><Text strong>使用说明:</Text> 管理不同AI提供商的成本策略，包括模型定价和阶梯价格设置</span>
          </Space>
        }
        type="info"
        showIcon
        style={{ marginBottom: '20px' }}
      />
      
      <div style={{ backgroundColor: '#fff', padding: '20px', borderRadius: '8px', boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        <ProviderList 
          pricingConfig={pricingConfig}
          loading={loading}
          onAddProvider={handleAddProvider}
          onEditProvider={handleEditProvider}
          onDeleteProvider={handleDeleteProvider}
          onAddModel={handleAddModel}
          onEditModel={handleEditModel}
          onEditTokenPricing={handleEditTokenPricing}
          onDeleteModel={handleDeleteModel}
          onCopyModel={handleCopyModel}
          refreshKey={refreshKey}
        />
      </div>

      <ProviderModal
        visible={isProviderModalVisible}
        form={form}
        providerOptions={providerOptions}
        editingProvider={editingProvider}
        onSave={handleSaveProvider}
        onCancel={() => {
          setIsProviderModalVisible(false);
          form.resetFields();
        }}
      />

      <ModelModal
        visible={isModelModalVisible}
        form={modelForm}
        modelOptions={modelOptions}
        filteredModelOptions={filteredModelOptions}
        selectedProvider={selectedProvider}
        editingModel={editingModel}
        modelsLoading={modelsLoading}
        onSave={handleSaveModel}
        onCancel={() => {
          setIsModelModalVisible(false);
          modelForm.resetFields();
        }}
        // onOpenChange={handleModelModalOpenChange}
      />

      <CopyModelModal
        visible={isCopyModelModalVisible}
        form={copyModelForm}
        selectedProvider={selectedProvider}
        sourceModel={sourceModelForCopy}
        onSave={handleSaveCopyModel}
        onCancel={() => {
          setIsCopyModelModalVisible(false);
          copyModelForm.resetFields();
          setSourceModelForCopy(null);
        }}
      />

      <TokenPricingModal
        visible={isTokenPricingModalVisible}
        form={tokenPricingForm}
        selectedModel={selectedModel}
        onSave={handleSaveTokenPricing}
        onCancel={() => {
          setIsTokenPricingModalVisible(false);
          tokenPricingForm.resetFields();
          setSelectedModel(null);
        }}
      />
    </PageContainer>
  );
};

export default PricingManagementPage;