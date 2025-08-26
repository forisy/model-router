import React from 'react';
import {
  Card,
  Space,
  Typography,
  Collapse
} from 'antd';

const { Text, Paragraph } = Typography;

const InstructionsCard = () => {
  return (
    <Card title="使用说明">
      <Space direction="vertical" style={{ width: '100%' }}>
        <Text>1. 选择提供商、模型和模式</Text>
        <Text>2. 输入各类Token的使用数量</Text>
        <Text>3. 点击"计算成本"按钮获取计算结果</Text>

        <Collapse ghost items={[
          {
            key: '1',
            label: '详细说明',
            children: (
              <>
                <Paragraph>
                  <Text strong>支持的模式：</Text>
                  <ul>
                    <li><Text>标准模式 (standard) - 默认模式</Text></li>
                    <li><Text>深度思考模式 (thinking) - 适用于复杂推理任务</Text></li>
                  </ul>
                </Paragraph>

                <Paragraph>
                  <Text strong>支持的Token类型：</Text>
                  <ul>
                    <li><Text>Prompt Tokens - 输入Token</Text></li>
                    <li><Text>Completion Tokens - 输出Token</Text></li>
                    <li><Text>Cached Tokens - 缓存Token</Text></li>
                    <li><Text>Audio Tokens - 音频Token</Text></li>
                    <li><Text>Image Tokens - 图像Token</Text></li>
                    <li><Text>Embedding Tokens - 嵌入Token</Text></li>
                    <li><Text>自定义Token类型 - 可添加任意自定义类型</Text></li>
                  </ul>
                </Paragraph>

                <Paragraph>
                  <Text strong>阶梯定价：</Text>
                  <ul>
                    <li><Text>系统支持基于使用量的阶梯定价，不同使用量区间可以设置不同的单价</Text></li>
                    <li><Text>限额单位：1K Token数量</Text></li>
                    <li><Text>特殊值：-1 表示无限大</Text></li>
                    <li><Text>价格单位：人民币每1000个Token</Text></li>
                    <li><Text>计算方式：按阶梯顺序计算，直到用完所有Token</Text></li>
                  </ul>
                </Paragraph>

                <Paragraph>
                  <Text strong>计算示例：</Text>
                  <Text>如果定价为前1000个1K Token每个¥0.03/1K tokens，超出部分每个¥0.06/1K tokens，那么使用150万个Token的成本为：</Text>
                  <Text>(1,000,000 / 1000) × ¥0.03 + (500,000 / 1000) × ¥0.06 = 1000 × ¥0.03 + 500 × ¥0.06 = ¥30.00 + ¥30.00 = ¥60.00</Text>
                </Paragraph>
              </>
            )
          }
        ]} />

        <Text type="secondary">注意：成本计算基于pricing.json中的成本策略配置</Text>
      </Space>
    </Card>
  );
};

export default InstructionsCard;