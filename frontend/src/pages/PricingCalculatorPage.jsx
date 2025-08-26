import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { 
  Form, 
  Row, 
  Col,
  message,
  Space
} from 'antd';
import { CalculatorOutlined } from '@ant-design/icons';
import PricingCalculatorForm from '../components/admin/PricingCalculator/PricingCalculatorForm';
import PricingResult from '../components/admin/PricingCalculator/PricingResult';
import InstructionsCard from '../components/admin/PricingCalculator/InstructionsCard';
import { usePricingCalculator } from '../components/admin/PricingCalculator/usePricingCalculator';
import PageContainer from '../components/admin/PageContainer';

const PricingCalculatorPage = () => {
  const [form] = Form.useForm();
  const [selectedProvider, setSelectedProvider] = useState(null);
  
  const { 
    isCalculating,
    calculateCost,
    // 解构出新添加的状态和函数
    providers: providersList,
    isProvidersLoading: providersLoading,
    getModelsByProvider,
    fetchProvidersList
  } = usePricingCalculator();

  // 用于存储计算结果的状态
  const [result, setResult] = useState(null);

  // 获取指定提供商的模型列表
  const {
    data: modelsList = [],
    isLoading: modelsLoading,
    refetch: fetchModelsList
  } = useQuery({
    ...getModelsByProvider(selectedProvider),
    onSuccess: (data) => {
      // 可以在这里添加成功获取模型后的处理逻辑
      console.log('成功获取模型列表:', data);
    },
    onError: (error) => {
      console.error('获取模型列表失败:', error);
      message.error('获取模型列表失败');
    }
  });

  const onFinish = async (values) => {
    // 添加调试日志
    console.log('Received values in onFinish:', values);
    
    try {
      const data = await calculateCost(values);
      setResult(data); // 保存计算结果
      message.success('成本计算成功');
    } catch (error) {
      message.error(error.message || '成本计算失败');
    }
  };

  // 当提供商改变时更新 selectedProvider 状态
  const handleProviderChange = (providerId) => {
    setSelectedProvider(providerId);
  };

  return (
    <PageContainer
      title={
        <Space>
          <CalculatorOutlined />
          成本计算器
        </Space>
      }
    >
      <Row gutter={24}>
        <Col span={12}>
          <PricingCalculatorForm 
            form={form} 
            onFinish={onFinish} 
            loading={isCalculating}
            // 传递新的 props
            providersList={providersList}
            modelsList={modelsList}
            providersLoading={providersLoading}
            modelsLoading={modelsLoading}
            fetchProvidersList={fetchProvidersList}
            onProviderChange={handleProviderChange}
          />
        </Col>
        
        <Col span={12}>
          <PricingResult result={result} />
          
          <InstructionsCard />
        </Col>
      </Row>
    </PageContainer>
  );
};

export default PricingCalculatorPage;