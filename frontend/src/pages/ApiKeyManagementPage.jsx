import React, { useState } from 'react';
import { 
  Table, 
  Button, 
  Modal, 
  Form, 
  Input, 
  InputNumber, 
  message, 
  Card, 
  Row, 
  Col,
  Tag,
  Space,
  Popconfirm,
  Switch
} from 'antd';
import { PlusOutlined, DeleteOutlined, EditOutlined } from '@ant-design/icons';
import moment from 'moment';
import { 
  useApiKeys, 
  useCreateApiKey, 
  useUpdateApiKey, 
  useDeleteApiKey,
  useToggleApiKey
} from '../components/admin/ApiKeys/useApiKeys';

const ApiKeyManagementPage = () => {
  const [modalVisible, setModalVisible] = useState(false);
  const [editingKey, setEditingKey] = useState(null);
  const [form] = Form.useForm();
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [selectedKey, setSelectedKey] = useState(null);

  // 使用 React Query 获取 API 密钥列表
  const { data: keys = [], isLoading, refetch } = useApiKeys();
  
  // 使用 React Query 的 mutation hooks
  const { mutate: createApiKey } = useCreateApiKey();
  const { mutate: updateApiKey } = useUpdateApiKey();
  const { mutate: deleteApiKey } = useDeleteApiKey();
  const { mutate: toggleApiKey } = useToggleApiKey();

  const handleCreate = async (values) => {
    createApiKey(values, {
      onSuccess: (data) => {
        message.success('API密钥创建成功');
        setModalVisible(false);
        form.resetFields();
        
        // 显示新创建的API密钥详情
        setSelectedKey(data);
        setDetailModalVisible(true);
        
        // 刷新列表
        refetch();
      },
      onError: (error) => {
        message.error(error.message || '创建失败');
      }
    });
  };

  const handleUpdate = async (keyId, values) => {
    updateApiKey({ id: keyId, data: values }, {
      onSuccess: () => {
        message.success('API密钥更新成功');
        setModalVisible(false);
        setEditingKey(null);
        form.resetFields();
        
        // 刷新列表
        refetch();
      },
      onError: (error) => {
        message.error(error.message || '更新失败');
      }
    });
  };

  const handleDelete = async (keyId) => {
    deleteApiKey(keyId, {
      onSuccess: () => {
        message.success('API密钥删除成功');
        
        // 刷新列表
        refetch();
      },
      onError: (error) => {
        message.error(error.message || '删除失败');
      }
    });
  };

  const handleToggleEnabled = async (keyId, is_active) => {
    toggleApiKey({ id: keyId, is_active }, {
      onSuccess: () => {
        message.success(`API密钥已${is_active ? '启用' : '禁用'}`);
        
        // 刷新列表
        refetch();
      },
      onError: (error) => {
        message.error(error.message || '状态更新失败');
      }
    });
  };

  const handleSubmit = (values) => {
    if (editingKey) {
      handleUpdate(editingKey.id, values);
    } else {
      handleCreate(values);
    }
  };

  const handleEdit = (record) => {
    setEditingKey(record);
    form.setFieldsValue({
      name: record.name,
      expires_in_days: null, // 过期时间在编辑时不清空，但不显示具体值
      is_active: record.is_active
    });
    setModalVisible(true);
  };

  const handleCreateNew = () => {
    setEditingKey(null);
    form.resetFields();
    setModalVisible(true);
  };

  const columns = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (is_active, record) => (
        <Switch
          checked={is_active}
          onChange={(checked) => handleToggleEnabled(record.id, checked)}
          checkedChildren="启用"
          unCheckedChildren="禁用"
        />
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (created_at) => moment(created_at).format('YYYY-MM-DD HH:mm:ss'),
      sorter: (a, b) => moment(a.created_at).unix() - moment(b.created_at).unix(),
    },
    {
      title: '过期时间',
      dataIndex: 'expires_at',
      key: 'expires_at',
      render: (expires_at) => 
        expires_at ? moment(expires_at).format('YYYY-MM-DD HH:mm:ss') : '永不过期',
    },
    {
      title: '最后使用',
      dataIndex: 'last_used',
      key: 'last_used',
      render: (last_used) => 
        last_used ? moment(last_used).format('YYYY-MM-DD HH:mm:ss') : '从未使用',
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
          <Button 
            type="link" 
            icon={<EditOutlined />} 
            onClick={() => handleEdit(record)}
          >
            编辑
          </Button>
          <Popconfirm
            title="确定要删除这个API密钥吗?"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" icon={<DeleteOutlined />} danger>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <Row>
      <Col span={24}>
        <Card 
          title="API密钥管理" 
          extra={
            <Button 
              type="primary" 
              icon={<PlusOutlined />} 
              onClick={handleCreateNew}
            >
              创建API密钥
            </Button>
          }
        >
          <Table
            columns={columns}
            dataSource={keys}
            loading={isLoading}
            rowKey="id"
            pagination={{
              pageSize: 10,
              showSizeChanger: true,
              showQuickJumper: true,
            }}
            scroll={{ x: true }}
          />
        </Card>
      </Col>

      <Modal
        title={editingKey ? "编辑API密钥" : "创建API密钥"}
        open={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          setEditingKey(null);
          form.resetFields();
        }}
        onOk={() => form.submit()}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
        >
          <Form.Item
            label="名称"
            name="name"
            rules={[{ required: true, message: '请输入名称!' }]}
          >
            <Input placeholder="请输入API密钥名称" />
          </Form.Item>

          {!editingKey && (
            <Form.Item
              label="过期时间(天)"
              name="expires_in_days"
            >
              <InputNumber 
                placeholder="留空表示永不过期" 
                min={1}
                style={{ width: '100%' }}
              />
            </Form.Item>
          )}

          {editingKey && (
            <Form.Item
              label="状态"
              name="is_active"
              valuePropName="checked"
            >
              <Switch checkedChildren="启用" unCheckedChildren="禁用" />
            </Form.Item>
          )}
        </Form>
      </Modal>

      <Modal
        title="API密钥详情"
        open={detailModalVisible}
        onCancel={() => {
          setDetailModalVisible(false);
          setSelectedKey(null);
        }}
        footer={null}
        width={600}
      >
        {selectedKey && (
          <div>
            <p><strong>名称:</strong> {selectedKey.name}</p>
            <p><strong>API密钥:</strong> <Tag color="blue">{selectedKey.key}</Tag></p>
            <p><strong>状态:</strong> 
              <Tag color={selectedKey.is_active ? 'green' : 'red'}>
                {selectedKey.is_active ? '启用' : '禁用'}
              </Tag>
            </p>
            <p><strong>创建时间:</strong> {moment(selectedKey.created_at).format('YYYY-MM-DD HH:mm:ss')}</p>
            <p>
              <strong>过期时间:</strong> 
              {selectedKey.expires_at ? moment(selectedKey.expires_at).format('YYYY-MM-DD HH:mm:ss') : '永不过期'}
            </p>
            <p>
              <strong>最后使用:</strong> 
              {selectedKey.last_used ? moment(selectedKey.last_used).format('YYYY-MM-DD HH:mm:ss') : '从未使用'}
            </p>
            <p style={{ color: 'red', fontWeight: 'bold' }}>
              <strong>提示:</strong> 请妥善保管您的API密钥，只显示一次！
            </p>
          </div>
        )}
      </Modal>
    </Row>
  );
};

export default ApiKeyManagementPage;