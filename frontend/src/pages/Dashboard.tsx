import { Row, Col, Card, Statistic, Button, Typography } from "antd";
import {
  TranslationOutlined,
  ScanOutlined,
  GlobalOutlined,
  CheckCircleOutlined,
  SyncOutlined,
  CloseCircleOutlined,
} from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import { useTaskQueue } from "../hooks/useTaskQueue";

const { Title, Paragraph } = Typography;

export default function Dashboard() {
  const navigate = useNavigate();
  const { activeCount, completedCount, failedCount } = useTaskQueue();

  const quickActions = [
    {
      icon: <TranslationOutlined style={{ fontSize: 32, color: "#1a73e8" }} />,
      title: "智能翻译",
      desc: "上传文档或粘贴文本，多语种互译并保留排版",
      path: "/translation",
      color: "#e8f0fe",
    },
    {
      icon: <ScanOutlined style={{ fontSize: 32, color: "#34a853" }} />,
      title: "批量 OCR",
      desc: "批量图片文字提取，支持 ZIP 压缩包上传",
      path: "/ocr",
      color: "#e6f4ea",
    },
    {
      icon: <GlobalOutlined style={{ fontSize: 32, color: "#ea4335" }} />,
      title: "网页提取",
      desc: "一键提取网页正文，过滤广告和导航",
      path: "/extraction",
      color: "#fce8e6",
    },
  ];

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto" }}>
      <div className="page-header">
        <Title level={3}>工作台</Title>
        <Paragraph type="secondary">欢迎使用 DocFlow 智能文档处理平台</Paragraph>
      </div>

      {/* Stats */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="处理中"
              value={activeCount}
              prefix={<SyncOutlined spin />}
              valueStyle={{ color: "#1a73e8" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="已完成"
              value={completedCount}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: "#34a853" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="失败"
              value={failedCount}
              prefix={<CloseCircleOutlined />}
              valueStyle={{ color: "#ea4335" }}
            />
          </Card>
        </Col>
      </Row>

      {/* Quick Actions */}
      <Title level={4} style={{ marginBottom: 16 }}>
        快速操作
      </Title>
      <Row gutter={[16, 16]}>
        {quickActions.map((action) => (
          <Col xs={24} sm={8} key={action.path}>
            <Card
              hoverable
              onClick={() => navigate(action.path)}
              style={{ height: "100%", cursor: "pointer" }}
            >
              <div
                style={{
                  width: 56,
                  height: 56,
                  borderRadius: 12,
                  background: action.color,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  marginBottom: 16,
                }}
              >
                {action.icon}
              </div>
              <Title level={5}>{action.title}</Title>
              <Paragraph type="secondary" style={{ marginBottom: 0 }}>
                {action.desc}
              </Paragraph>
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  );
}
