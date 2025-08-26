import React from 'react';
import { 
  Card, 
  Space, 
  Row, 
  Col,
  Button,
  Select,
  DatePicker,
  Tag,
  Modal
} from 'antd';
import { 
  FilterOutlined,
  DownloadOutlined,
  DeleteOutlined
} from '@ant-design/icons';

const { RangePicker } = DatePicker;
const { Option } = Select;
const { confirm } = Modal;

const FilterSection = ({ 
  filters, 
  setFilters, 
  models, 
  providers, 
  applyFilters, 
  resetFilters,
  exportData,
  clearAllData,
  searchModels
}) => {
  // 处理提供商改变
  const handleProviderChange = (value) => {
    setFilters({
      ...filters, 
      provider: value,
      model: undefined // 清除模型选择
    });
  };

  // 处理模型改变
  const handleModelChange = (value) => {
    setFilters({
      ...filters, 
      model: value
    });
  };

  // 处理日期范围改变
  const handleDateRangeChange = (dates) => {
    setFilters({
      ...filters, 
      dateRange: dates
    });
  };

  // 渲染模型选项
  const renderModelOption = (model) => {
    // 如果模型ID以virtual/开头，显示虚拟模型标签
    if (model.startsWith('virtual/')) {
      return (
        <div>
          {model}
          <Tag color="blue" style={{ marginLeft: 8 }}>虚拟</Tag>
        </div>
      );
    }
    return model;
  };

  // 自定义过滤函数
  const filterOption = (input, option) => {
    // 获取选项的文本内容
    const text = option.children;
    // 如果是字符串，直接比较
    if (typeof text === 'string') {
      return text.toLowerCase().indexOf(input.toLowerCase()) >= 0;
    }
    // 如果是React元素，提取文本内容进行比较
    if (typeof text === 'object' && text.props && text.props.children) {
      // 对于虚拟模型，text.props.children[0] 是模型名称
      const modelText = text.props.children[0];
      return modelText && modelText.toLowerCase().indexOf(input.toLowerCase()) >= 0;
    }
    return false;
  };

  // 显示清空确认对话框
  const showClearConfirm = () => {
    confirm({
      title: '确认清空所有用量数据?',
      content: '此操作将永久删除所有用量记录，无法恢复。您确定要继续吗?',
      okText: '确认',
      okType: 'danger',
      cancelText: '取消',
      onOk() {
        clearAllData();
      },
      onCancel() {
        console.log('取消清空操作');
      },
    });
  };

  return (
    <Card style={{ marginBottom: '20px' }}>
      <Space direction="vertical" style={{ width: '100%' }}>
        <Row gutter={16} align="middle">
          <Col>
            <FilterOutlined /> 筛选条件:
          </Col>
          <Col>
            <RangePicker 
              value={filters.dateRange}
              onChange={handleDateRangeChange}
              allowClear={false}
            />
          </Col>
          <Col>
            <Select 
              style={{ width: 200 }}
              placeholder="选择提供商"
              value={filters.provider}
              onChange={handleProviderChange}
              allowClear
            >
              {providers.map(provider => (
                <Option key={provider.id} value={provider.id}>{provider.name || provider.id}</Option>
              ))}
            </Select>
          </Col>
          <Col>
            <Select 
              style={{ width: 200 }}
              placeholder="选择模型"
              value={filters.model}
              onChange={handleModelChange}
              allowClear
              optionFilterProp="children"
              showSearch
              filterOption={filterOption}
              onSearch={searchModels}
            >
              {models.map(model => (
                <Option key={model} value={model}>
                  {renderModelOption(model)}
                </Option>
              ))}
            </Select>
          </Col>
          <Col>
            <Space>
              <Button type="primary" onClick={applyFilters}>应用</Button>
              <Button onClick={resetFilters}>重置</Button>
              <Button icon={<DownloadOutlined />} onClick={exportData}>导出</Button>
              <Button icon={<DeleteOutlined />} onClick={showClearConfirm} danger>清空</Button>
            </Space>
          </Col>
        </Row>
      </Space>
    </Card>
  );
};

export default FilterSection;