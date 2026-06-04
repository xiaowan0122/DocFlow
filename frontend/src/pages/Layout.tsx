import React, { useState } from "react";
import { Layout as AntLayout, Menu, Typography } from "antd";
import {
  TranslationOutlined,
  ScanOutlined,
  GlobalOutlined,
  DashboardOutlined,
  UnorderedListOutlined,
  SettingOutlined,
} from "@ant-design/icons";
import { useNavigate, useLocation } from "react-router-dom";
import { useTaskPolling } from "../hooks/useTaskPolling";
import { useTaskQueue } from "../hooks/useTaskQueue";

const { Sider, Content } = AntLayout;

const menuItems = [
  { key: "/", icon: <DashboardOutlined />, label: "工作台" },
  { key: "/translation", icon: <TranslationOutlined />, label: "智能翻译" },
  { key: "/ocr", icon: <ScanOutlined />, label: "批量 OCR" },
  { key: "/extraction", icon: <GlobalOutlined />, label: "网页提取" },
  { key: "/tasks", icon: <UnorderedListOutlined />, label: "任务列表" },
  { key: "/settings", icon: <SettingOutlined />, label: "系统设置" },
];

interface LayoutProps {
  children: React.ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const { activeCount } = useTaskQueue();

  // Start polling for all active tasks
  useTaskPolling();

  return (
    <AntLayout style={{ minHeight: "100vh" }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        width={220}
        style={{
          borderRight: "1px solid #f0f0f0",
          boxShadow: "2px 0 8px rgba(0,0,0,0.04)",
        }}
      >
        <div
          style={{
            height: 64,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          <Typography.Title
            level={4}
            style={{
              margin: 0,
              color: "#1a73e8",
              fontWeight: 700,
              letterSpacing: 1,
            }}
          >
            {collapsed ? "DF" : "DocFlow"}
          </Typography.Title>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ borderRight: 0, marginTop: 8 }}
        />
      </Sider>
      <AntLayout>
        <Content
          style={{
            padding: 24,
            background: "#f5f5f5",
            overflow: "auto",
            maxHeight: "100vh",
          }}
        >
          {children}
        </Content>
      </AntLayout>
    </AntLayout>
  );
}
