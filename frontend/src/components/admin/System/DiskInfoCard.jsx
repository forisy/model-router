import React from 'react';
import { Card, Statistic, Progress, Row, Col } from 'antd';
import { DatabaseOutlined } from '@ant-design/icons';

const DiskInfoCard = ({ systemInfo, loading }) => {
  const renderProgress = (percent) => (
    <Progress
      percent={percent}
      status={percent > 80 ? 'exception' : percent > 60 ? 'warning' : 'normal'}
      strokeColor={percent > 80 ? '#ff4d4f' : percent > 60 ? '#faad14' : '#52c41a'}
    />
  );

  return (
    <Card title="磁盘信息" loading={loading}>
      {systemInfo && (
        <>
          <Statistic 
            title="磁盘使用率" 
            value={systemInfo.disk_percent} 
            suffix="%" 
            prefix={<DatabaseOutlined />}
          />
          {renderProgress(systemInfo.disk_percent)}
          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col span={12}>
              <Statistic 
                title="总空间" 
                value={systemInfo.disk_total_gb} 
                suffix="GB" 
              />
            </Col>
            <Col span={12}>
              <Statistic 
                title="已用空间" 
                value={systemInfo.disk_used_gb} 
                suffix="GB"
              />
            </Col>
          </Row>
        </>
      )}
    </Card>
  );
};

export default DiskInfoCard;