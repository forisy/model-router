import React from 'react';
import { Card, Collapse, Descriptions, Statistic, Row, Col } from 'antd';

const UsageInfo = ({ usageInfo }) => {
  if (!usageInfo) return null;

  const items = [
    {
      key: '1',
      label: '用量详情',
      children: (
        <>
          <Row gutter={16}>
            <Col span={8}>
              <Statistic 
                title="提示词Token" 
                value={usageInfo.prompt_tokens || 0} 
                precision={0}
              />
            </Col>
            <Col span={8}>
              <Statistic 
                title="完成Token" 
                value={usageInfo.completion_tokens || 0} 
                precision={0}
              />
            </Col>
            <Col span={8}>
              <Statistic 
                title="总Token" 
                value={usageInfo.total_tokens || 0} 
                precision={0}
              />
            </Col>
          </Row>
          
          {(usageInfo.prompt_tokens_details || usageInfo.completion_tokens_details) && (
            <Descriptions 
              bordered 
              column={1} 
              size="small" 
              style={{ marginTop: '16px' }}
            >
              {usageInfo.prompt_tokens_details && (
                <Descriptions.Item label="提示词详情">
                  <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
                    {JSON.stringify(usageInfo.prompt_tokens_details, null, 2)}
                  </pre>
                </Descriptions.Item>
              )}
              {usageInfo.completion_tokens_details && (
                <Descriptions.Item label="完成详情">
                  <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
                    {JSON.stringify(usageInfo.completion_tokens_details, null, 2)}
                  </pre>
                </Descriptions.Item>
              )}
            </Descriptions>
          )}
        </>
      )
    }
  ];

  return (
    <Card style={{ marginBottom: '20px' }} size="small">
      <Collapse items={items} ghost />
    </Card>
  );
};

export default UsageInfo;