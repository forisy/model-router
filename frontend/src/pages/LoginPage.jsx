import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Form, Input, Button, Checkbox, message, Card, Row, Col, Typography } from 'antd';
import { UserOutlined, LockOutlined, MailOutlined } from '@ant-design/icons';
import { login, register } from '../utils/auth';
import { useAuth } from '../contexts/AuthContext';
import './LoginPage.css';

const { Title, Text } = Typography;

const LoginPage = () => {
  const [isLogin, setIsLogin] = useState(true);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { login: authLogin } = useAuth();

  const from = location.state?.from?.pathname || '/';

  const onFinish = async (values) => {
    setLoading(true);
    try {
      if (isLogin) {
        // 登录
        const result = await login(values.username, values.password);
        if (result.success) {
          authLogin(result.user);
          message.success('登录成功');
          navigate(from, { replace: true });
        } else {
          message.error(result.error || '登录失败');
        }
      } else {
        // 注册
        const result = await register(values.username, values.email, values.password);
        if (result.success) {
          authLogin(result.user);
          message.success('注册成功');
          navigate(from, { replace: true });
        } else {
          message.error(result.error || '注册失败');
        }
      }
    } catch (error) {
      message.error(isLogin ? '登录失败' : '注册失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      <div className="login-background">
        <div className="background-overlay"></div>
      </div>
      
      <Row justify="center" align="middle" className="login-row">
        <Col xs={22} sm={20} md={16} lg={10} xl={8}>
          <div className="login-header">
            <div className="logo-placeholder">
              <div className="logo-icon">🤖</div>
            </div>
            <Title level={2} className="login-title">
              Model Router
            </Title>
            <Text type="secondary" className="login-subtitle">
              AI 模型管理与路由平台
            </Text>
          </div>
          
          <Card className="login-card">
            <Title level={4} className="form-title">
              {isLogin ? "登录到您的账户" : "创建新账户"}
            </Title>
            
            <Form
              name="login_form"
              initialValues={{ remember: true }}
              onFinish={onFinish}
              layout="vertical"
            >
              <Form.Item
                name="username"
                rules={[{ required: true, message: '请输入用户名!' }]}
                className="form-item"
              >
                <Input 
                  prefix={<UserOutlined className="site-form-item-icon" />} 
                  placeholder="用户名" 
                  size="large"
                  className="login-input"
                />
              </Form.Item>
              
              {!isLogin && (
                <Form.Item
                  name="email"
                  rules={[
                    { required: true, message: '请输入邮箱!' },
                    { type: 'email', message: '请输入有效的邮箱地址!' }
                  ]}
                  className="form-item"
                >
                  <Input 
                    prefix={<MailOutlined className="site-form-item-icon" />} 
                    placeholder="邮箱" 
                    size="large"
                    className="login-input"
                  />
                </Form.Item>
              )}

              <Form.Item
                name="password"
                rules={[{ required: true, message: '请输入密码!' }]}
                className="form-item"
              >
                <Input.Password
                  prefix={<LockOutlined className="site-form-item-icon" />}
                  type="password"
                  placeholder="密码"
                  size="large"
                  className="login-input"
                />
              </Form.Item>

              {isLogin && (
                <Form.Item className="form-item">
                  <div className="login-options">
                    <Form.Item name="remember" valuePropName="checked" noStyle>
                      <Checkbox>记住我</Checkbox>
                    </Form.Item>
                    <Button type="link" className="forgot-password">
                      忘记密码?
                    </Button>
                  </div>
                </Form.Item>
              )}

              <Form.Item className="form-item">
                <Button 
                  type="primary" 
                  htmlType="submit" 
                  className="login-form-button" 
                  loading={loading} 
                  size="large"
                  block
                >
                  {isLogin ? '登录' : '注册'}
                </Button>
                
                <div className="switch-form">
                  <Text type="secondary">
                    {isLogin ? '还没有账号?' : '已有账号?'}{' '}
                  </Text>
                  <Button 
                    type="link" 
                    onClick={() => setIsLogin(!isLogin)}
                    className="switch-form-button"
                  >
                    {isLogin ? '立即注册' : '立即登录'}
                  </Button>
                </div>
              </Form.Item>
            </Form>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default LoginPage;