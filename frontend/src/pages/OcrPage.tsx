import { useState } from "react";
import {
  Upload,
  Button,
  Select,
  Card,
  Typography,
  message,
  Progress,
  Space,
  Switch,
  List,
} from "antd";
import {
  InboxOutlined,
  ScanOutlined,
} from "@ant-design/icons";
import type { RcFile, UploadFile } from "antd/es/upload";
import { uploadBatchOcr } from "../api/ocr";
import { useTaskStore } from "../store";
import ExportButton from "../components/ExportButton/ExportButton";

const { Title, Paragraph, Text } = Typography;
const { Dragger } = Upload;

const OUTPUT_FORMATS = [
  { value: "docx", label: "Word (.docx)" },
  { value: "pdf", label: "PDF" },
  { value: "md", label: "Markdown" },
  { value: "txt", label: "纯文本 (.txt)" },
];

export default function OcrPage() {
  const [outputFormat, setOutputFormat] = useState("docx");
  const [preserveLayout, setPreserveLayout] = useState(true);
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [currentTaskId, setCurrentTaskId] = useState<string | null>(null);
  const { tasks, addTask } = useTaskStore();

  const currentTask = tasks.find((t) => t.taskId === currentTaskId);

  const handleUpload = async () => {
    if (fileList.length === 0) {
      message.warning("请先选择图片或压缩包文件");
      return;
    }

    const files = fileList.map((f) => f.originFileObj as File).filter(Boolean);
    if (files.length === 0) {
      message.warning("文件无效，请重新选择");
      return;
    }

    try {
      const result = await uploadBatchOcr(files, outputFormat, preserveLayout);
      addTask({
        taskId: result.task_id,
        taskType: "ocr",
        status: "queued",
        progress: 0,
        createdAt: new Date().toISOString(),
      });
      setCurrentTaskId(result.task_id);
      message.success(`批量 OCR 任务已提交 (${files.length} 个文件)`);
    } catch {
      message.error("上传失败，请重试");
    }
  };

  const handleBeforeUpload = (file: RcFile) => {
    setFileList((prev) => [
      ...prev,
      {
        uid: `${Date.now()}-${file.name}`,
        name: file.name,
        status: "done",
        originFileObj: file,
      } as UploadFile,
    ]);
    return false; // Prevent auto-upload
  };

  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <div className="page-header">
        <Title level={3}>批量 OCR</Title>
        <Paragraph type="secondary">
          上传多张图片或 ZIP/RAR 压缩包，按顺序提取文字并导出为结构化文档
        </Paragraph>
      </div>

      {/* Settings */}
      <Card size="small" style={{ marginBottom: 16 }}>
        <Space wrap size="middle">
          <span>
            <Text strong>导出格式：</Text>
            <Select
              value={outputFormat}
              onChange={setOutputFormat}
              options={OUTPUT_FORMATS}
              style={{ width: 160 }}
            />
          </span>
          <span>
            <Text strong>保留排版：</Text>
            <Switch checked={preserveLayout} onChange={setPreserveLayout} />
          </span>
        </Space>
      </Card>

      {/* Upload Area */}
      <Card>
        <Dragger
          accept=".jpg,.jpeg,.png,.zip,.rar"
          beforeUpload={handleBeforeUpload}
          fileList={fileList}
          onRemove={(f) => setFileList((prev) => prev.filter((p) => p.uid !== f.uid))}
          multiple
          showUploadList={{ showPreviewIcon: true, showRemoveIcon: true }}
        >
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">点击或拖拽图片/压缩包到此区域</p>
          <p className="ant-upload-hint">
            支持 JPG、PNG、ZIP、RAR。文件将按名称排序依次处理。
          </p>
        </Dragger>

        {fileList.length > 0 && (
          <div style={{ marginTop: 16 }}>
            <Text>已选择 {fileList.length} 个文件：</Text>
            <List
              size="small"
              dataSource={fileList}
              renderItem={(f) => <List.Item>{f.name}</List.Item>}
              style={{ marginTop: 8 }}
            />
          </div>
        )}

        <Button
          type="primary"
          icon={<ScanOutlined />}
          onClick={handleUpload}
          disabled={fileList.length === 0}
          style={{ marginTop: 16 }}
          block
        >
          开始 OCR ({fileList.length > 0 ? `${fileList.length} 个文件` : "请先选择文件"})
        </Button>
      </Card>

      {/* Progress */}
      {currentTask && (
        <Card title="任务进度" style={{ marginTop: 16 }}>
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
              taskType="ocr"
              formats={["docx", "pdf", "md", "txt"]}
            />
          )}
        </Card>
      )}
    </div>
  );
}
