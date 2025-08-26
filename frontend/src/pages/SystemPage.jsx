import React from 'react';
import { Row, Col, App } from 'antd';
import CpuInfoCard from '../components/admin/System/CpuInfoCard';
import MemoryInfoCard from '../components/admin/System/MemoryInfoCard';
import DiskInfoCard from '../components/admin/System/DiskInfoCard';
import SystemInfoCard from '../components/admin/System/SystemInfoCard';
import NetworkInfoCard from '../components/admin/System/NetworkInfoCard';
import { useSystemInfo } from '../components/admin/System/useSystemInfo';

const SystemPage = React.memo(() => {
  const { message } = App.useApp();
  const { data: systemInfo, loading } = useSystemInfo(message);

  return (
    <div style={{ padding: '20px' }}>
      <h1>系统运行信息</h1>

      <div style={{ marginTop: 20 }}>
        <Row gutter={[16, 16]}>
          <Col span={12}>
            <CpuInfoCard systemInfo={systemInfo} loading={loading} />
          </Col>

          <Col span={12}>
            <MemoryInfoCard systemInfo={systemInfo} loading={loading} />
          </Col>
        </Row>

        <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
          <Col span={12}>
            <DiskInfoCard systemInfo={systemInfo} loading={loading} />
          </Col>

          <Col span={12}>
            <SystemInfoCard systemInfo={systemInfo} loading={loading} />
          </Col>
        </Row>

        <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
          <Col span={24}>
            <NetworkInfoCard systemInfo={systemInfo} loading={loading} />
          </Col>
        </Row>
      </div>
    </div>
  );
});

export default SystemPage;