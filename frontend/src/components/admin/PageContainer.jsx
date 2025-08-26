import React from 'react';
import { Card } from 'antd';

const PageContainer = ({ children, title, extra }) => {
  return (
    <Card 
      title={title} 
      extra={extra}
      style={{ 
        height: '100%',
        overflow: 'hidden'
      }}
    >
      <div style={{ 
        height: 'calc(100vh - 180px)', 
        overflowY: 'auto', 
        overflowX: 'hidden',
        paddingRight: '10px'
      }}>
        {children}
      </div>
    </Card>
  );
};

export default PageContainer;