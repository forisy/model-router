import React from 'react';
import { Card, Statistic, Row, Col } from 'antd';
import { CloudServerOutlined, ClockCircleOutlined } from '@ant-design/icons';

const SystemInfoCard = ({ systemInfo, loading }) => {
  return (
    <Card title="系统信息" loading={loading}>
      {systemInfo && (
        <>
          <Statistic 
            title="操作系统" 
            value={`${systemInfo.os_system} ${systemInfo.os_release}`} 
            prefix={<CloudServerOutlined />}
          />
          <Statistic 
            title="Python版本" 
            value={systemInfo.python_version} 
            style={{ marginTop: 16 }}
          />
          <Statistic 
            title="系统启动时间" 
            value={systemInfo.boot_time} 
            style={{ marginTop: 16 }}
            prefix={<ClockCircleOutlined />}
          />
        </>
      )}
    </Card>
  );
};

export default SystemInfoCard;