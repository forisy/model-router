import React from 'react';
import { Card, Statistic, Progress, Row, Col } from 'antd';

const MemoryInfoCard = ({ systemInfo, loading }) => {
  const renderProgress = (percent) => (
    <Progress
      percent={percent}
      status={percent > 80 ? 'exception' : percent > 60 ? 'warning' : 'normal'}
      strokeColor={percent > 80 ? '#ff4d4f' : percent > 60 ? '#faad14' : '#52c41a'}
    />
  );

  return (
    <Card title="内存信息" loading={loading}>
      {systemInfo && (
        <>
          <Statistic 
            title="内存使用率" 
            value={systemInfo.memory_percent} 
            suffix="%"
          />
          {renderProgress(systemInfo.memory_percent)}
          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col span={12}>
              <Statistic 
                title="总内存" 
                value={systemInfo.memory_total_gb} 
                suffix="GB" 
              />
            </Col>
            <Col span={12}>
              <Statistic 
                title="可用内存" 
                value={systemInfo.memory_available_gb} 
                suffix="GB"
              />
            </Col>
          </Row>
        </>
      )}
    </Card>
  );
};

export default MemoryInfoCard;