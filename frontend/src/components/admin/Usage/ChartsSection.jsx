import React from 'react';
import { 
  Divider,
  Row, 
  Col,
  Card
} from 'antd';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend, 
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell
} from 'recharts';

// 颜色配置
const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8', '#82CA9D'];

const ChartsSection = ({ usageSummary }) => {
  // 处理按模型统计的数据，合并虚拟模型和实际模型
  const processModelData = (data) => {
    if (!data) return [];
    
    // 使用Map来聚合数据
    const modelMap = new Map();
    
    data.forEach(item => {
      // 使用虚拟模型名称作为key，如果存在的话
      const key = item.model_name;
      
      if (modelMap.has(key)) {
        // 如果已存在，累加数据
        const existing = modelMap.get(key);
        modelMap.set(key, {
          ...existing,
          prompt_tokens: existing.prompt_tokens + (item.prompt_tokens || 0),
          completion_tokens: existing.completion_tokens + (item.completion_tokens || 0),
          cached_tokens: existing.cached_tokens + (item.cached_tokens || 0),
          audio_tokens: existing.audio_tokens + (item.audio_tokens || 0),
          reasoning_tokens: existing.reasoning_tokens + (item.reasoning_tokens || 0),
          total_tokens: existing.total_tokens + (item.total_tokens || 0),
          cost: existing.cost + (item.cost || 0),
          requests: existing.requests + (item.requests || 0)
        });
      } else {
        // 如果不存在，直接添加
        modelMap.set(key, { ...item });
      }
    });
    
    // 转换为数组并按成本排序
    return Array.from(modelMap.values()).sort((a, b) => b.cost - a.cost);
  };

  // 处理后的模型数据
  const processedModelData = processModelData(usageSummary.by_model);

  return (
    <>
      {processedModelData && processedModelData.length > 0 && (
        <>
          <Divider orientation="left">按模型统计</Divider>
          <Row gutter={16} style={{ marginBottom: '20px' }}>
            <Col span={12}>
              <Card title="按模型的Token使用量">
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={processedModelData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="model_name" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="prompt_tokens" name="提示词Token" fill="#8884d8" />
                    <Bar dataKey="completion_tokens" name="完成Token" fill="#82ca9d" />
                    <Bar dataKey="cached_tokens" name="缓存Token" fill="#FFBB28" />
                    <Bar dataKey="audio_tokens" name="音频Token" fill="#FF8042" />
                    <Bar dataKey="reasoning_tokens" name="推理Token" fill="#8884D8" />
                  </BarChart>
                </ResponsiveContainer>
              </Card>
            </Col>
            <Col span={12}>
              <Card title="按模型的成本分布">
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={processedModelData}
                      cx="50%"
                      cy="50%"
                      labelLine={true}
                      label={({ model_name, cost }) => `${model_name}: ${parseFloat(cost).toFixed(4)}`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="cost"
                      nameKey="model_name"
                    >
                      {processedModelData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => [`${parseFloat(value).toFixed(6)}`, '成本']} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </Card>
            </Col>
          </Row>
        </>
      )}

      {usageSummary.by_provider && usageSummary.by_provider.length > 0 && (
        <>
          <Divider orientation="left">按提供商统计</Divider>
          <Row gutter={16} style={{ marginBottom: '20px' }}>
            <Col span={12}>
              <Card title="按提供商的Token使用量">
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={usageSummary.by_provider}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="provider_id" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="prompt_tokens" name="提示词Token" fill="#8884d8" />
                    <Bar dataKey="completion_tokens" name="完成Token" fill="#82ca9d" />
                    <Bar dataKey="cached_tokens" name="缓存Token" fill="#FFBB28" />
                    <Bar dataKey="audio_tokens" name="音频Token" fill="#FF8042" />
                    <Bar dataKey="reasoning_tokens" name="推理Token" fill="#8884D8" />
                  </BarChart>
                </ResponsiveContainer>
              </Card>
            </Col>
            <Col span={12}>
              <Card title="按提供商的成本分布">
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={usageSummary.by_provider}
                      cx="50%"
                      cy="50%"
                      labelLine={true}
                      label={({ provider_id, cost }) => `${provider_id}: ${parseFloat(cost).toFixed(4)}`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="cost"
                      nameKey="provider_id"
                    >
                      {usageSummary.by_provider.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => [`${parseFloat(value).toFixed(6)}`, '成本']} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </Card>
            </Col>
          </Row>
        </>
      )}
    </>
  );
};

export default ChartsSection;