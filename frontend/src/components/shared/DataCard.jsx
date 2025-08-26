import React from 'react';
import { Card, Spin } from 'antd';

const DataCard = ({ title, children, loading = false }) => {
  return (
    <Card title={title} style={{ marginBottom: '20px' }}>
      <Spin spinning={loading}>
        {children}
      </Spin>
    </Card>
  );
};

export default DataCard;