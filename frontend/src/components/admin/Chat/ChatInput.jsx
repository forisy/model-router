import React, { useState } from 'react';
import { Space, Button, Input, Select, Row, Col, Alert, Spin } from 'antd';
import { SendOutlined, SyncOutlined } from '@ant-design/icons';

const { TextArea } = Input;
const { Option } = Select;

const ChatInput = ({ 
  inputValue, 
  setInputValue, 
  loading, 
  onSend,
  onKeyPress,
  models,
  selectedModel,
  setSelectedModel,
  selectedMode,
  setSelectedMode,
  error,
  setSearchModel // 使用新的搜索设置函数
}) => {

  // 处理搜索
  const handleSearch = (value) => {
    // 直接设置搜索文本，触发React Query重新获取数据
    setSearchModel(value);
  };

  // 直接使用传入的模型列表
  const filteredModels = models;

  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      {/* 错误提示 */}
      {error && (
        <Alert 
          message={error} 
          type="error" 
          showIcon 
          closable
          onClose={() => window.location.reload()}
        />
      )}
      
      {/* 模型和模式选择 */}
      <Row gutter={16}>
        <Col span={12}>
          <Select
            style={{ width: '100%' }}
            placeholder="选择模型"
            value={selectedModel}
            onChange={(value) => {
              console.log('Model selected:', value); // 添加调试日志
              setSelectedModel(value);
            }}
            disabled={loading}
            showSearch
            onSearch={handleSearch}
            filterOption={false} // 禁用本地筛选
            notFoundContent={null}
          >
            {filteredModels.map(model => {
              // 获取模型ID和显示名称
              const modelId = model.id;
              const modelName = model.name;
              
              // 检查是否为虚拟模型
              const isVirtual = modelId.startsWith('virtual/');
              return (
                <Option key={modelId} value={modelId}>
                  {modelId}
                  {isVirtual && (
                    <span style={{ 
                      fontSize: '0.8em', 
                      color: '#1890ff', 
                      marginLeft: '8px',
                      background: '#e6f7ff',
                      padding: '2px 4px',
                      borderRadius: '4px'
                    }}>
                      虚拟模型
                    </span>
                  )}
                </Option>
              );
            })}
          </Select>
        </Col>
        <Col span={12}>
          <Select
            style={{ width: '100%' }}
            placeholder="选择模式"
            value={selectedMode}
            onChange={setSelectedMode}
            disabled={loading}
          >
            <Option value="standard">标准模式</Option>
            <Option value="thinking">深度思考模式</Option>
          </Select>
        </Col>
      </Row>
      
      {/* 输入框 */}
      <TextArea
        rows={4}
        value={inputValue}
        onChange={(e) => setInputValue(e.target.value)}
        onPressEnter={onKeyPress}
        placeholder="输入你的消息... (Shift+Enter换行)"
        disabled={loading}
        style={{ resize: 'none' }}
      />
      
      {/* 操作按钮 */}
      <Row justify="end">
        <Col>
          <Button 
            type="primary" 
            icon={loading ? <SyncOutlined spin /> : <SendOutlined />}
            onClick={onSend}
            loading={loading}
            disabled={!inputValue.trim() || loading}
          >
            {loading ? '发送中...' : '发送'}
          </Button>
        </Col>
      </Row>
    </Space>
  );
};

export default ChatInput;