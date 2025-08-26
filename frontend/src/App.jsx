import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Layout, Menu, Button, Dropdown, Avatar, message } from 'antd';
import { Routes, Route, Link } from 'react-router-dom';
import { 
  MenuUnfoldOutlined, 
  MenuFoldOutlined, 
  UserOutlined, 
  VideoCameraOutlined, 
  SettingOutlined, 
  DashboardOutlined, 
  MessageOutlined, 
  BarChartOutlined, 
  DollarOutlined, 
  CalculatorOutlined, 
  GroupOutlined,
  KeyOutlined,
  LogoutOutlined,
  ProfileOutlined
} from '@ant-design/icons';
import ConfigPage from './pages/ConfigPage';
import ModelsPage from './pages/ModelsPage';
import SystemPage from './pages/SystemPage';
import ApiKeyPoolsConfig from './pages/ApiKeyPoolsConfig';
import ChatPage from './pages/ChatPage';
import UsagePage from './pages/UsagePage';
import PricingManagementPage from './pages/PricingManagementPage';
import PricingCalculatorPage from './pages/PricingCalculatorPage';
import VirtualModelsPage from './pages/VirtualModelsPage';
import LoginPage from './pages/LoginPage';
import UserProfilePage from './pages/UserProfilePage';
import ApiKeyManagementPage from './pages/ApiKeyManagementPage';
import { useAuth } from './contexts/AuthContext';
import { logout } from './utils/auth';
import './App.css';

const { Header, Sider, Content } = Layout;

function App() {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout: authLogout, loading } = useAuth();
  const [selectedKeys, setSelectedKeys] = useState(['1']);

  useEffect(() => {
    // 根据路径设置选中的菜单项
    const path = location.pathname;
    if (path === '/') {
      setSelectedKeys(['1']);
    } else if (path === '/models') {
      setSelectedKeys(['2']);
    } else if (path === '/virtual-models') {
      setSelectedKeys(['9']);
    } else if (path === '/system') {
      setSelectedKeys(['3']);
    } else if (path === '/keypools') {
      setSelectedKeys(['4']);
    } else if (path === '/chat') {
      setSelectedKeys(['5']);
    } else if (path === '/usage') {
      setSelectedKeys(['6']);
    } else if (path === '/pricing') {
      setSelectedKeys(['7']);
    } else if (path === '/pricing/calculator') {
      setSelectedKeys(['8']);
    } else if (path === '/access-api-key') {
      setSelectedKeys(['10']);
    } else if (path === '/profile') {
      setSelectedKeys(['11']);
    }
  }, [location.pathname]);

  const handleLogout = () => {
    logout();
    authLogout();
    navigate('/login');
    message.success('已退出登录');
  };

  const userMenuItems = [
    {
      key: 'profile',
      icon: <ProfileOutlined />,
      label: <Link to="/profile">个人信息</Link>,
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: handleLogout,
    },
  ];

  useEffect(() => {
    // 如果仍在加载用户状态，则不进行重定向
    if (loading) {
      return;
    }
    
    // 检查本地存储中的认证状态作为后备
    const accessToken = localStorage.getItem('access_token');
    const hasLocalAuth = !!accessToken;
    
    // 如果访问登录页面且已登录，则重定向到主页
    if (user && location.pathname === '/login') {
      navigate('/', { replace: true });
    }
    // 如果未登录且访问受保护的页面，则重定向到登录页面
    // 但要考虑到可能还在加载用户状态的情况
    else if (!user && !loading && hasLocalAuth && location.pathname !== '/login') {
      // 有本地认证信息但React Query还没有获取到用户信息，尝试重新获取
      // 这种情况可能发生在页面刷新后
    }
    else if (!user && !loading && !hasLocalAuth && location.pathname !== '/login') {
      navigate('/login', { state: { from: location }, replace: true });
    }
  }, [user, location, loading]); // 依赖于 user、location 和 loading 的变化

  // 如果仍在加载用户状态，显示加载指示器
  if (loading) {
    return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>加载中...</div>;
  }

  // 登录页面不需要布局
  if (location.pathname === '/login') {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
      </Routes>
    );
  }

  return (
    <Layout hasSider style={{ minHeight: '100vh' }}>
      <Sider 
        trigger={null} 
        collapsible 
        collapsed={collapsed}
        style={{
          overflow: 'auto',
          height: '100vh',
          position: 'fixed',
          left: 0,
          top: 0,
          bottom: 0
        }}
      >
        <div className="logo" />
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={selectedKeys}
          items={[
            {
              key: '1',
              icon: <UserOutlined />,
              label: <Link to="/">提供商管理</Link>,
            },
            {
              key: '2',
              icon: <SettingOutlined />,
              label: <Link to="/models">模型配置</Link>,
            },
            {
              key: '9',
              icon: <GroupOutlined />,
              label: <Link to="/virtual-models">虚拟模型</Link>,
            },
            {
              key: '4',
              icon: <SettingOutlined />,
              label: <Link to="/keypools">密钥池管理</Link>,
            },
            {
              key: '10',
              icon: <KeyOutlined />,
              label: <Link to="/access-api-key">API密钥管理</Link>,
            },
            {
              key: '5',
              icon: <MessageOutlined />,
              label: <Link to="/chat">聊天测试</Link>,
            },
            {
              key: '6',
              icon: <BarChartOutlined />,
              label: <Link to="/usage">用量统计</Link>,
            },
            {
              key: '7',
              icon: <DollarOutlined />,
              label: <Link to="/pricing">成本策略</Link>,
            },
            {
              key: '8',
              icon: <CalculatorOutlined />,
              label: <Link to="/pricing/calculator">成本计算器</Link>,
            },
            {
              key: '3',
              icon: <DashboardOutlined />,
              label: <Link to="/system">系统管理</Link>,
            },
          ]}
        />
      </Sider>
      <Layout 
        className={collapsed ? "site-layout site-layout-collapse" : "site-layout"}
        style={{ 
          marginLeft: collapsed ? 80 : 200,
          minHeight: '100vh',
          overflow: 'hidden'
        }}
      >
        <Header className="site-layout-background">
          <Button
            type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed(!collapsed)}
            style={{
              fontSize: '16px',
              width: 64,
              height: 64,
            }}
          />
          {user && (
            <div style={{ marginRight: 24 }}>
              <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
                <Avatar style={{ backgroundColor: '#1890ff', cursor: 'pointer' }} icon={<UserOutlined />} />
              </Dropdown>
            </div>
          )}
        </Header>
        <Content>
          <div className="content-wrapper">
            <Routes>
              <Route path="/" element={<ConfigPage />} />
              <Route path="/models" element={<ModelsPage />} />
              <Route path="/virtual-models" element={<VirtualModelsPage />} />
              <Route path="/system" element={<SystemPage />} />
              <Route path="/keypools" element={<ApiKeyPoolsConfig />} />
              <Route path="/chat" element={<ChatPage />} />
              <Route path="/usage" element={<UsagePage />} />
              <Route path="/pricing" element={<PricingManagementPage />} />
              <Route path="/pricing/calculator" element={<PricingCalculatorPage />} />
              <Route path="/access-api-key" element={<ApiKeyManagementPage />} />
              <Route path="/profile" element={<UserProfilePage />} />
            </Routes>
          </div>
        </Content>
      </Layout>
    </Layout>
  );
}

export default App;
