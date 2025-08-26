import React from 'react';
import { 
  Row, 
  Col,
  Card,
  Statistic
} from 'antd';

const SummarySection = ({ usageSummary }) => {
  return (
    <Row gutter={16} style={{ marginBottom: '20px' }}>
      <Col span={4}>
        <Card>
          <Statistic 
            title="总请求数" 
            value={usageSummary.summary?.total_requests || 0} 
          />
        </Card>
      </Col>
      <Col span={4}>
        <Card>
          <Statistic 
            title="提示词Token" 
            value={usageSummary.summary?.total_prompt_tokens || 0} 
            suffix="tokens"
          />
        </Card>
      </Col>
      <Col span={4}>
        <Card>
          <Statistic 
            title="完成Token" 
            value={usageSummary.summary?.total_completion_tokens || 0} 
            suffix="tokens"
          />
        </Card>
      </Col>
      <Col span={4}>
        <Card>
          <Statistic 
            title="缓存Token" 
            value={usageSummary.summary?.total_cached_tokens || 0} 
            suffix="tokens"
          />
        </Card>
      </Col>
      <Col span={4}>
        <Card>
          <Statistic 
            title="音频Token" 
            value={usageSummary.summary?.total_audio_tokens || 0} 
            suffix="tokens"
          />
        </Card>
      </Col>
      <Col span={4}>
        <Card>
          <Statistic 
            title="推理Token" 
            value={usageSummary.summary?.total_reasoning_tokens || 0} 
            suffix="tokens"
          />
        </Card>
      </Col>
      <Col span={4}>
        <Card>
          <Statistic 
            title="总Token数" 
            value={usageSummary.summary?.total_tokens || 0} 
            suffix="tokens"
          />
        </Card>
      </Col>
      <Col span={4}>
        <Card>
          <Statistic 
            title="总成本" 
            value={usageSummary.summary?.total_cost ? parseFloat(usageSummary.summary.total_cost).toFixed(6) : 0} 
            prefix="$"
          />
        </Card>
      </Col>
    </Row>
  );
};

export default SummarySection;