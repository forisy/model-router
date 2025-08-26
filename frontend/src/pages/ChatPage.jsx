import React, { useState } from 'react';
import { Typography, Spin, Alert } from 'antd';
import ChatMessages from '../components/admin/Chat/ChatMessages';
import UsageInfo from '../components/admin/Chat/UsageInfo';
import ChatInput from '../components/admin/Chat/ChatInput';
import { useChat } from '../components/admin/Chat/useChat';

const { Title } = Typography;

const ChatPage = () => {
  const {
    messages,
    loading,
    usageInfo,
    error,
    models,
    providers,
    selectedModel,
    setSelectedModel,
    selectedMode,
    setSelectedMode,
    sendMessage,
    clearMessages,
    retryLastMessage,
    refreshModels,
    setSearchModel
  } = useChat();
  
  const [inputValue, setInputValue] = useState('');

  const handleSend = async () => {
    const success = await sendMessage(inputValue);
    if (success) {
      setInputValue('');
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div style={{ padding: '20px', maxWidth: '900px', margin: '0 auto' }}>
      <Title level={2} style={{ textAlign: 'center', marginBottom: '24px' }}>
        模型路由聊天
      </Title>
      
      <ChatMessages 
        messages={messages} 
        onClear={clearMessages}
        onRetry={retryLastMessage}
      />
      
      <UsageInfo usageInfo={usageInfo} />
      
      <ChatInput
        inputValue={inputValue}
        setInputValue={setInputValue}
        loading={loading}
        onSend={handleSend}
        onKeyPress={handleKeyPress}
        models={models}
        selectedModel={selectedModel}
        setSelectedModel={setSelectedModel}
        selectedMode={selectedMode}
        setSelectedMode={setSelectedMode}
        error={error}
        setSearchModel={setSearchModel}
      />
    </div>
  );
};

export default ChatPage;