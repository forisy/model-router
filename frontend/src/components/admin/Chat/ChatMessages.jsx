import React, { useEffect, useRef } from 'react';
import { Card, List, Button, Space } from 'antd';
import { ReloadOutlined, DeleteOutlined } from '@ant-design/icons';

const ChatMessages = ({ messages, onClear, onRetry }) => {
  const messagesEndRef = useRef(null);

  // 滚动到最新消息
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // 使用useRef来存储每个消息的显示状态，避免组件重渲染时丢失状态
  const displayStates = useRef(new Map());

  // 打字机组件 (优化版 - 响应实时内容更新)
  const TypewriterText = React.memo(({ messageId, content = '', isStreaming }) => {
    const [displayedText, setDisplayedText] = React.useState(() => {
      const state = displayStates.current.get(messageId);
      return state || '';
    });

    const lastContentRef = React.useRef(displayedText);
    const rafIdRef = React.useRef(null);
    const currentIndexRef = React.useRef(displayedText.length);

    React.useEffect(() => {
      if (rafIdRef.current) {
        cancelAnimationFrame(rafIdRef.current);
      }

      // 保存目标内容
      displayStates.current.set(messageId, content);

      // 如果内容减少了（例如重置），直接更新
      if (content.length < lastContentRef.current.length) {
        setDisplayedText(content);
        lastContentRef.current = content;
        currentIndexRef.current = content.length;
        return;
      }

      // 计算新增内容
      const baseText = lastContentRef.current;
      const newContent = content.slice(baseText.length);

      // 如果有新增内容，启动打字机效果
      if (newContent.length > 0) {
        const typeText = () => {
          const currentLength = lastContentRef.current.length;
          const targetLength = content.length; // 直接使用传入的 content 长度

          if (currentLength < targetLength) {
            // 每次更新 1-2 个字符
            const charsToAdd = Math.min(2, targetLength - currentLength);
            const newText = content.slice(0, currentLength + charsToAdd); // 从传入的 content 切片
            
            setDisplayedText(newText);
            displayStates.current.set(messageId, newText);
            lastContentRef.current = newText;
            currentIndexRef.current = newText.length;
            
            // 如果还没达到目标，继续下一帧
            if (newText.length < targetLength) {
              rafIdRef.current = requestAnimationFrame(typeText);
            }
          }
        };

        rafIdRef.current = requestAnimationFrame(typeText);
      } else {
        // 无新增内容或 content 为空，直接显示
        setDisplayedText(content);
        lastContentRef.current = content;
        currentIndexRef.current = content.length;
      }

      return () => {
        if (rafIdRef.current) {
          cancelAnimationFrame(rafIdRef.current);
        }
      };
    }, [content, messageId]); // 注意：移除了 isStreaming 依赖，因为我们直接依赖 content

    // 格式化显示内容 (这部分保持不变)
    const formatDisplayContent = (text) => {
      if (!text) return '';
      
      return text.split('\n').map((paragraph, index, array) => {
        const isLastParagraph = index === array.length - 1;
        
        return (
          <p key={index} style={{ margin: '0 0 10px 0' }}>
            {paragraph}
            {isLastParagraph && isStreaming && (
              <span style={{ 
                animation: 'blink 1s infinite',
                marginLeft: '2px'
              }}>|</span>
            )}
          </p>
        );
      });
    };

    return (
      <div style={{ 
        lineHeight: '1.5',
        whiteSpace: 'pre-wrap',
        wordBreak: 'break-word'
      }}>
        {formatDisplayContent(displayedText)}
        {isStreaming && !displayedText && (
          <span style={{ 
            animation: 'blink 1s infinite',
            marginLeft: '2px'
          }}>|</span>
        )}
      </div>
    );
  }, (prevProps, nextProps) => {
    // 自定义比较函数，只有当关键属性变化时才重新渲染
    return prevProps.messageId === nextProps.messageId && 
           prevProps.content === nextProps.content && 
           prevProps.isStreaming === nextProps.isStreaming;
  });

  // 清理不再需要的消息状态
  useEffect(() => {
    const currentMessageIds = new Set(messages.map(msg => msg.id));
    const storedIds = Array.from(displayStates.current.keys());
    
    // 删除已经不存在的消息状态
    storedIds.forEach(id => {
      if (!currentMessageIds.has(id)) {
        displayStates.current.delete(id);
      }
    });
  }, [messages]);

  return (
    <Card 
      style={{ marginBottom: '20px' }}
      title="对话记录"
      extra={
        <Space>
          <Button 
            icon={<ReloadOutlined />} 
            onClick={onRetry}
            size="small"
          >
            重试
          </Button>
          <Button 
            icon={<DeleteOutlined />} 
            onClick={onClear}
            size="small"
            danger
          >
            清空
          </Button>
        </Space>
      }
    >
      <style>
        {`
          @keyframes blink {
            0%, 100% { opacity: 1; }
            50% { opacity: 0; }
          }
        `}
      </style>
      <List
        dataSource={messages}
        renderItem={message => {
          // 确保消息内容是字符串类型
          const safeContent = typeof message.content === 'string' ? message.content : '';
          
          return (
            <List.Item style={{ 
              justifyContent: message.role === 'user' ? 'flex-end' : 'flex-start',
              textAlign: message.role === 'user' ? 'right' : 'left',
              padding: '10px 0'
            }}>
              <div style={{ 
                maxWidth: '85%',
                padding: '12px 16px',
                borderRadius: '18px',
                backgroundColor: message.role === 'user' ? '#1890ff' : '#f0f0f0',
                color: message.role === 'user' ? 'white' : 'black',
                boxShadow: '0 1px 2px rgba(0,0,0,0.1)'
              }}>
                <div style={{ 
                  fontWeight: 'bold', 
                  marginBottom: '8px',
                  fontSize: '14px'
                }}>
                  {message.role === 'user' ? '你' : '助手'}
                </div>
                <TypewriterText 
                  messageId={message.id}
                  content={safeContent} 
                  isStreaming={message.isStreaming}
                />
              </div>
            </List.Item>
          );
        }}
      />
      <div ref={messagesEndRef} />
    </Card>
  );
};

export default ChatMessages;