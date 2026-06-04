import { useState } from "react";
import {
  Tabs,
  Upload,
  Button,
  Select,
  Card,
  Typography,
  Input,
  message,
  Progress,
  Space,
  Tag,
} from "antd";
import {
  InboxOutlined,
  FileTextOutlined,
  UploadOutlined,
  DownloadOutlined,
} from "@ant-design/icons";
import type { RcFile } from "antd/es/upload";
import {
  uploadDocumentForTranslation,
  translateText,
  detectLanguage,
  getTranslationDownloadUrl,
} from "../api/translation";
import { useTaskStore } from "../store";
import ExportButton from "../components/ExportButton/ExportButton";

const { Title, Paragraph, Text } = Typography;
const { TextArea } = Input;
const { Dragger } = Upload;

const LANGUAGES = [
  { value: "auto", label: "自动检测" },
  { value: "zh", label: "中文" },
  { value: "en", label: "English" },
  { value: "ko", label: "한국어" },
  { value: "ja", label: "日本語" },
];

const OUTPUT_FORMATS = [
  { value: "docx", label: "Word (.docx)" },
  { value: "pdf", label: "PDF" },
  { value: "md", label: "Markdown" },
  { value: "txt", label: "纯文本 (.txt)" },
];

export default function TranslationPage() {
  const [sourceLang, setSourceLang] = useState("auto");
  const [targetLang, setTargetLang] = useState("en");
  const [outputFormat, setOutputFormat] = useState("docx");
  const [textInput, setTextInput] = useState("");
  const [currentTaskId, setCurrentTaskId] = useState<string | null>(null);
  const [detectedLang, setDetectedLang] = useState<string | null>(null);
  const { tasks, addTask } = useTaskStore();

  const currentTask = tasks.find((t) => t.taskId === currentTaskId);

  const handleTextDetect = async () => {
    if (!textInput.trim()) return;
    try {
      const result = await detectLanguage(textInput);
      setDetectedLang(result.language);
      message.info(`检测到语言: ${result.language} (置信度: ${(result.confidence * 100).toFixed(0)}%)`);
    } catch {
      message.error("语言检测失败");
    }
  };

  const handleDocumentUpload = async (file: RcFile) => {
    try {
      const result = await uploadDocumentForTranslation(
        file,
        sourceLang,
        targetLang,
        outputFormat
      );
      addTask({
        taskId: result.task_id,
        taskType: "translation",
        status: "queued",
        progress: 0,
        createdAt: new Date().toISOString(),
      });
      setCurrentTaskId(result.task_id);
      message.success(`文件已上传，任务 ID: ${result.task_id.slice(0, 8)}...`);
    } catch {
      message.error("上传失败，请重试");
    }
    return false; // Prevent antd auto-upload
  };

  const handleTextTranslate = async () => {
    if (!textInput.trim()) {
      message.warning("请输入要翻译的文本");
      return;
    }
    try {
      const result = await translateText(textInput, sourceLang, targetLang, outputFormat);
      addTask({
        taskId: result.task_id,
        taskType: "translation",
        status: "queued",
        progress: 0,
        createdAt: new Date().toISOString(),
      });
      setCurrentTaskId(result.task_id);
      message.success(`翻译任务已提交，任务 ID: ${result.task_id.slice(0, 8)}...`);
    } catch {
      message.error("翻译请求失败，请重试");
    }
  };

  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <div className="page-header">
        <Title level={3}>智能翻译</Title>
        <Paragraph type="secondary">
          支持文档翻译和文本翻译，多语种互译，保留原文档排版
        </Paragraph>
      </div>

      {/* Language & Output Selectors */}
      <Card size="small" style={{ marginBottom: 16 }}>
        <Space wrap size="middle">
          <span>
            <Text strong>源语言：</Text>
            <Select
              value={sourceLang}
              onChange={setSourceLang}
              options={LANGUAGES}
              style={{ width: 140 }}
            />
          </span>
          <span>
            <Text strong>目标语言：</Text>
            <Select
              value={targetLang}
              onChange={setTargetLang}
              options={LANGUAGES.filter((l) => l.value !== "auto")}
              style={{ width: 140 }}
            />
          </span>
          <span>
            <Text strong>导出格式：</Text>
            <Select
              value={outputFormat}
              onChange={setOutputFormat}
              options={OUTPUT_FORMATS}
              style={{ width: 160 }}
            />
          </span>
        </Space>
        {detectedLang && (
          <Tag color="blue" style={{ marginTop: 8 }}>
            检测到: {LANGUAGES.find((l) => l.value === detectedLang)?.label || detectedLang}
          </Tag>
        )}
      </Card>

      <Tabs
        items={[
          {
            key: "document",
            label: (
              <span>
                <FileTextOutlined /> 文档翻译
              </span>
            ),
            children: (
              <Card>
                <Dragger
                  accept=".pdf,.docx,.doc,.md,.txt,.jpg,.jpeg,.png"
                  beforeUpload={handleDocumentUpload}
                  showUploadList={false}
                  maxCount={1}
                >
                  <p className="ant-upload-drag-icon">
                    <InboxOutlined />
                  </p>
                  <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
                  <p className="ant-upload-hint">
                    支持 PDF、Word、Markdown、TXT、JPG、PNG 格式
                  </p>
                </Dragger>
              </Card>
            ),
          },
          {
            key: "text",
            label: (
              <span>
                <UploadOutlined /> 文本翻译
              </span>
            ),
            children: (
              <Card>
                <TextArea
                  rows={8}
                  value={textInput}
                  onChange={(e) => setTextInput(e.target.value)}
                  placeholder="在此输入或粘贴要翻译的文本..."
                  style={{ marginBottom: 12 }}
                />
                <Space>
                  <Button onClick={handleTextDetect} type="default">
                    检测语言
                  </Button>
                  <Button onClick={handleTextTranslate} type="primary">
                    开始翻译
                  </Button>
                </Space>
              </Card>
            ),
          },
        ]}
      />

      {/* Task Progress */}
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
              taskType="translation"
              formats={["docx", "pdf", "md", "txt"]}
            />
          )}
        </Card>
      )}
    </div>
  );
}
