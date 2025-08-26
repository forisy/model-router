import React from 'react';
import { Card, Statistic, Progress, Row, Col } from 'antd';
import { CarOutlined } from '@ant-design/icons';

const CpuInfoCard = ({ systemInfo, loading }) => {
  const renderProgress = (percent) => (
    <Progress
      percent={percent}
      status={percent > 80 ? 'exception' : percent > 60 ? 'warning' : 'normal'}
      strokeColor={percent > 80 ? '#ff4d4f' : percent > 60 ? '#faad14' : '#52c41a'}
    />
  );

  return (
    <Card title="CPU信息" loading={loading}>
      {systemInfo && (
        <>
          <Statistic 
            title="CPU使用率" 
            value={systemInfo.cpu_percent} 
            suffix="%" 
            prefix={<CarOutlined />}
          />
          {renderProgress(systemInfo.cpu_percent)}
          <Statistic 
            title="CPU核心数" 
            value={systemInfo.cpu_count} 
            style={{ marginTop: 16 }}
          />
        </>
      )}
    </Card>
  );
};

export default CpuInfoCard;