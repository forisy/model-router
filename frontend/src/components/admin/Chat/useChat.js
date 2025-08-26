import { useState, useEffect } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../../utils/apiClient';

export const useChat = () => {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [usageInfo, setUsageInfo] = useState(null);
  const [error, setError] = useState(null);
  const [selectedModel, setSelectedModel] = useState('openrouter/auto');
  const [selectedMode, setSelectedMode] = useState('standard');
  const [searchModelText, setSearchModelText] = useState(''); // 用于搜索的文本
  
  const queryClient = useQueryClient();

  // 使用 React Query 获取提供商列表
  const { data: providers = [], isLoading: isProvidersLoading } = useQuery({
    queryKey: ['providers'],
    queryFn: async () => {
      const response = await api.getProviders();
      if (!response.ok) {
        throw new Error('Failed to fetch providers');
      }
      const providersData = await response.json();
      // 确保每个提供商都有必要的字段
      return providersData.map(provider => ({
        ...provider,
        enabled: provider.enabled !== undefined ? provider.enabled : true,
        api_base: provider.api_base || '',
        models_url: provider.models_url || '',
        method: provider.method || 'POST',
        timeout: provider.timeout !== undefined ? provider.timeout : 30,
      }));
    },
  });

  // 统一处理模型数据的函数
  const processModelsData = (result) => {
    // 确保返回的数据结构正确
    if (!result || typeof result !== 'object') {
      return [];
    }
    
    let models = [];
    // 如果数据是对象且包含data字段，使用data字段
    if (result.data && Array.isArray(result.data)) {
      models = result.data;
    } 
    // 如果数据本身就是数组，直接使用
    else if (Array.isArray(result)) {
      models = result;
    }
    
    // 确保每个模型都有必要的字段
    return models.map(model => ({
      ...model,
      id: model.id || '',
      name: model.name || model.id || '',
      provider: model.provider || '',
      enabled: model.enabled !== undefined ? model.enabled : true,
      deleted: model.deleted !== undefined ? model.deleted : false,
      stream: model.stream !== undefined ? model.stream : false,
    }));
  };

  // 过滤出启用提供商的模型
  const getEnabledModels = (models, providers) => {
    if (!models.length || !providers.length) return [];
    
    // 获取启用的提供商ID列表
    const enabledProviders = providers
      .filter(provider => provider.enabled !== false) // enabled为true或未定义都算启用
      .map(provider => provider.id);
    
    // 过滤出启用提供商的模型，但保留虚拟模型
    return models
      .filter(model => {
        const result = enabledProviders.includes(model.provider) || model.id.startsWith('virtual/');
        return result;
      });
  };

  // 使用 React Query 获取模型列表（包含虚拟模型）
  // 搜索时也使用相同的查询，通过查询参数控制
  const { data: modelsData = [], isLoading: isModelsLoading } = useQuery({
    queryKey: ['models', searchModelText], // 将搜索文本作为查询键的一部分
    queryFn: async () => {
      const params = { include_virtual: 'true' };
      if (searchModelText) {
        params.search = searchModelText;
        params.per_page = 50; // 增加每页数量以提供更多搜索结果
        params.page = 1;
      }
      
      const response = await api.getModels(params);
      if (!response.ok) {
        throw new Error('Failed to fetch models');
      }
      const result = await response.json();
      return processModelsData(result);
    },
  });

  // 获取启用的模型列表
  const enabledModels = getEnabledModels(modelsData, providers);

  // 设置默认选择
  useEffect(() => {
    if (enabledModels.length > 0 && !enabledModels.some(model => model.id === selectedModel)) {
      setSelectedModel(enabledModels[0].id);
    }
  }, [enabledModels, selectedModel]);

  // 改进的流式响应处理函数
  const handleStreamResponse = async (response) => {
    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let done = false;
    let buffer = ''; // 用于存储未完成的行
    
    // 创建一个新的助手消息ID
    const assistantMessageId = Date.now();
    
    try {
      // 1. 首先初始化一条空的助手消息，并标记为流式
      setMessages(prev => [
        ...prev, 
        {
          id: assistantMessageId,
          role: 'assistant',
          content: '',
          isStreaming: true
        }
      ]);

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        
        if (value) {
          // 将新数据添加到缓冲区
          buffer += decoder.decode(value, { stream: true });
          
          // 按行分割缓冲区
          const lines = buffer.split('\n');
          
          // 保留最后一行作为未完成的行（除非以换行符结尾）
          buffer = buffer.endsWith('\n') ? '' : lines.pop() || '';
          
          // 处理完整的行
          for (const line of lines) {
            if (!line.trim()) continue;
            
            // 处理SSE格式的数据
            if (line.startsWith('data:')) {
              const dataContent = line.substring(5).trim();
              
              if (dataContent === '[DONE]') {
                // 流结束
                continue;
              }
              
              if (dataContent) {
                try {
                  const jsonData = JSON.parse(dataContent);
                  
                  // 提取用量信息
                  if (jsonData.usage) {
                    setUsageInfo(prev => ({ ...prev, ...jsonData.usage }));
                  }
                  
                  // 提取文本内容
                  if (jsonData.choices && jsonData.choices[0] && jsonData.choices[0].delta) {
                    const delta = jsonData.choices[0].delta;
                    if (delta.content) {
                      // 确保内容是字符串且不为空
                      const contentToAdd = delta.content;
                      if (typeof contentToAdd === 'string' && contentToAdd.length > 0) {
                        // 2. 更新消息内容 (实时更新)
                        setMessages(prev => {
                          return prev.map(msg => {
                            if (msg.id === assistantMessageId) {
                              return {
                                ...msg,
                                content: (msg.content || '') + contentToAdd
                              };
                            }
                            return msg;
                          });
                        });
                      }
                    }
                  }
                } catch (error) {
                  // 如果不是有效的JSON，可能是纯文本内容
                  if (!line.toLowerCase().includes('openrouter processing')) {
                    // 确保内容是字符串且不为空
                    if (typeof line === 'string' && line.length > 0) {
                      // 2. 更新消息内容 (实时更新)
                      setMessages(prev => {
                        return prev.map(msg => {
                          if (msg.id === assistantMessageId) {
                            return {
                              ...msg,
                              content: (msg.content || '') + line
                            };
                          }
                          return msg;
                        });
                      });
                    }
                  }
                }
              }
            } else if (!line.toLowerCase().includes('openrouter processing')) {
              // 处理非SSE格式的纯文本内容
              // 确保内容是字符串且不为空
              if (typeof line === 'string' && line.length > 0) {
                // 2. 更新消息内容 (实时更新)
                setMessages(prev => {
                  return prev.map(msg => {
                    if (msg.id === assistantMessageId) {
                      return {
                        ...msg,
                        content: (msg.content || '') + line
                      };
                    }
                    return msg;
                  });
                });
              }
            }
          }
        }
      }
    } catch (error) {
      console.error('流式响应处理出错:', error);
      setError('流式响应处理出错: ' + error.message);
      // 添加错误信息到消息内容
      const errorMessage = '\n[流式响应处理出错]';
       // 更新消息内容 (实时更新)
      setMessages(prev => {
        return prev.map(msg => {
          if (msg.id === assistantMessageId) {
            return {
              ...msg,
              content: (msg.content || '') + errorMessage,
              isStreaming: false // 错误时停止流式
            };
          }
          return msg;
        });
      });
    } finally {
      // 3. 结束流式响应 (更新 isStreaming 状态)
      setMessages(prev => 
        prev.map(msg => 
          msg.id === assistantMessageId 
            ? { ...msg, isStreaming: false } 
            : msg
        )
      );
      reader.releaseLock();
    }
  };

  const sendMessage = async (inputValue) => {
    if (!inputValue || !inputValue.trim() || loading) return;
    
    // 清除之前的错误和用量信息
    setError(null);
    setUsageInfo(null);
    
    // 添加用户消息
    const userMessage = {
      id: Date.now(),
      role: 'user',
      content: inputValue.trim() // 确保内容是已清理的字符串
    };
    
    setMessages(prev => [...prev, userMessage]);
    setLoading(true);
    
    try {
      // 发送请求到后端
      const response = await api.post('/api/v1/admin/chat/completions', {
        model: selectedModel,
        messages: messages.concat(userMessage).map(msg => ({
          role: msg.role,
          content: msg.content ? msg.content.toString() : '' // 确保内容是字符串
        })),
        stream: true,
        stream_options: { include_usage: true }, // 添加 stream_options
        // 通过 enable_thinking 参数指定模式
        enable_thinking: selectedMode === 'thinking'
      });
      
      if (!response.ok) {
        // 尝试解析错误响应的JSON内容
        let errorMessage = `HTTP error! status: ${response.status}`;
        try {
          const errorData = await response.json();
          if (errorData.error) {
            errorMessage = errorData.error;
          }
        } catch (e) {
          // 如果无法解析JSON，使用响应文本
          try {
            const errorText = await response.text();
            if (errorText) {
              errorMessage = errorText;
            }
          } catch (e) {
            // 如果无法获取响应文本，保持默认错误消息
          }
        }
        throw new Error(errorMessage);
      }
      
      // 处理流式响应
      await handleStreamResponse(response);
      return true;
    } catch (error) {
      console.error('发送消息失败:', error);
      setError('发送消息失败: ' + error.message);
      setMessages(prev => [...prev, {
        id: Date.now(),
        role: 'assistant',
        content: '抱歉，发送消息时出现错误：' + (error.message || '未知错误')
      }]);
      return false;
    } finally {
      setLoading(false);
    }
  };

  const clearMessages = () => {
    setMessages([]);
    setUsageInfo(null);
    setError(null);
  };

  const retryLastMessage = async () => {
    // 找到最后一条用户消息并重新发送
    const userMessages = messages.filter(msg => msg.role === 'user');
    if (userMessages.length > 0) {
      const lastUserMessage = userMessages[userMessages.length - 1];
      // 移除最后一条助手消息（如果有）
      const lastAssistantMessageIndex = messages.findLastIndex(msg => msg.role === 'assistant');
      if (lastAssistantMessageIndex !== -1) {
        setMessages(prev => prev.slice(0, lastAssistantMessageIndex));
      }
      await sendMessage(lastUserMessage.content || '');
    }
  };

  // 刷新模型列表（当提供商配置更改时调用）
  const refreshModels = () => {
    queryClient.invalidateQueries({ queryKey: ['providers'] });
    queryClient.invalidateQueries({ queryKey: ['models'] });
  };

  return {
    messages,
    loading,
    usageInfo,
    error,
    models: enabledModels,
    providers,
    selectedModel,
    setSelectedModel,
    selectedMode,
    setSelectedMode,
    sendMessage,
    clearMessages,
    retryLastMessage,
    refreshModels,
    isProvidersLoading,
    isModelsLoading,
    setSearchModel: setSearchModelText // 导出搜索设置函数
  };
};