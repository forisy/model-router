import React from 'react';
import { Card, Statistic, Row, Col } from 'antd';

const NetworkInfoCard = ({ systemInfo, loading }) => {
  return (
    <Card title="网络信息" loading={loading}>
      {systemInfo && (
        <>
          <Row gutter={16}>
            <Col span={12}>
              <Statistic 
                title="发送数据" 
                value={systemInfo.network_bytes_sent_mb} 
                suffix="MB" 
              />
            </Col>
            <Col span={12}>
              <Statistic 
                title="接收数据" 
                value={systemInfo.network_bytes_recv_mb} 
                suffix="MB"
              />
            </Col>
          </Row>
        </>
      )}
    </Card>
  );
};

export default NetworkInfoCard;