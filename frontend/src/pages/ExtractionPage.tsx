import { useState } from "react";
import {
  Card,
  Typography,
  Input,
  Select,
  Button,
  message,
  Progress,
  Space,
} from "antd";
import { GlobalOutlined, ExportOutlined } from "@ant-design/icons";
import { extractUrl } from "../api/extraction";
import { useTaskStore } from "../store";
import ExportButton from "../components/ExportButton/ExportButton";

const { Title, Paragraph, Text } = Typography;

const OUTPUT_FORMATS = [
  { value: "markdown", label: "Markdown (.md)" },
  { value: "docx", label: "Word (.docx)" },
  { value: "pdf", label: "PDF" },
  { value: "txt", label: "纯文本 (.txt)" },
];

export default function ExtractionPage() {
  const [url, setUrl] = useState("");
  const [outputFormat, setOutputFormat] = useState("markdown");
  const [currentTaskId, setCurrentTaskId] = useState<string | null>(null);
  const { tasks, addTask } = useTaskStore();

  const currentTask = tasks.find((t) => t.taskId === currentTaskId);

  const handleExtract = async () => {
    const trimmedUrl = url.trim();
    if (!trimmedUrl) {
      message.warning("请输入网页 URL");
      return;
    }

    // Basic URL validation
    try {
      new URL(trimmedUrl);
    } catch {
      message.error("URL 格式不正确，请输入完整网址 (例如: https://example.com)");
      return;
    }

    try {
      const result = await extractUrl(trimmedUrl, outputFormat);
      addTask({
        taskId: result.task_id,
        taskType: "extraction",
        status: "queued",
        progress: 0,
        createdAt: new Date().toISOString(),
      });
      setCurrentTaskId(result.task_id);
      message.success(`提取任务已提交`);
    } catch {
      message.error("提取请求失败，请检查 URL 是否可访问");
    }
  };

  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <div className="page-header">
        <Title level={3}>网页内容提取</Title>
        <Paragraph type="secondary">
          输入网页 URL，自动提取正文内容并转换为结构化文档
        </Paragraph>
      </div>

      {/* URL Input */}
      <Card>
        <Space direction="vertical" style={{ width: "100%" }} size="middle">
          <div>
            <Text strong>网页地址</Text>
            <Input
              size="large"
              placeholder="https://example.com/article/..."
              prefix={<GlobalOutlined />}
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              onPressEnter={handleExtract}
              style={{ marginTop: 8 }}
            />
          </div>
          <div>
            <Text strong>导出格式</Text>
            <Select
              value={outputFormat}
              onChange={setOutputFormat}
              options={OUTPUT_FORMATS}
              style={{ width: 200, marginLeft: 8 }}
            />
          </div>
          <Button
            type="primary"
            size="large"
            icon={<ExportOutlined />}
            onClick={handleExtract}
            block
          >
            开始提取
          </Button>
        </Space>
      </Card>

      {/* Progress */}
      {currentTask && (
        <Card title="提取进度" style={{ marginTop: 16 }}>
          <Progress
            percent={currentTask.progress}
            status={
              currentTask.status === "failed"
                ? "exception"
                : currentTask.status === "completed"
                ? "success"
                : "active"
            }
          />
          <Paragraph style={{ marginTop: 8 }}>
            {currentTask.progressMessage || currentTask.status}
          </Paragraph>
          {currentTask.status === "completed" && (
            <ExportButton
              taskId={currentTask.taskId}
              taskType="extraction"
              formats={["markdown", "docx", "pdf", "txt"]}
            />
          )}
        </Card>
      )}
    </div>
  );
}
