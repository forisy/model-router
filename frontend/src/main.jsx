import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { ConfigProvider, App as AntdApp } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import './index.css'
import App from './App.jsx'
import { AuthProvider } from './contexts/AuthContext';
import { ReactQueryProvider } from './contexts/ReactQueryProvider';
import { ThemeProvider } from './contexts/ThemeContext';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ReactQueryProvider>
      <BrowserRouter>
        <ThemeProvider>
          <ConfigProvider locale={zhCN}>
            <AntdApp>
              <AuthProvider>
                <Routes>
                  <Route path="/*" element={<App />} />
                </Routes>
              </AuthProvider>
            </AntdApp>
          </ConfigProvider>
        </ThemeProvider>
      </BrowserRouter>
    </ReactQueryProvider>
  </StrictMode>,
)
