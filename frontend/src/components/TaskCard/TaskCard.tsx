import { Card, Progress, Tag, Space, Button } from "antd";
import {
  CheckCircleOutlined,
  SyncOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  TranslationOutlined,
  ScanOutlined,
  GlobalOutlined,
  DeleteOutlined,
} from "@ant-design/icons";
import type { TaskType, TaskStatus } from "../../api/types";
import ExportButton from "../ExportButton/ExportButton";

const STATUS_CONFIG: Record<TaskStatus, { color: string; icon: React.ReactNode; label: string }> = {
  pending: { color: "default", icon: <ClockCircleOutlined />, label: "等待中" },
  queued: { color: "processing", icon: <ClockCircleOutlined />, label: "已排队" },
  processing: { color: "processing", icon: <SyncOutlined spin />, label: "处理中" },
  completed: { color: "success", icon: <CheckCircleOutlined />, label: "已完成" },
  failed: { color: "error", icon: <CloseCircleOutlined />, label: "失败" },
  cancelled: { color: "warning", icon: <CloseCircleOutlined />, label: "已取消" },
};

const TYPE_ICONS: Record<TaskType, React.ReactNode> = {
  translation: <TranslationOutlined />,
  ocr: <ScanOutlined />,
  extraction: <GlobalOutlined />,
};

interface TaskCardProps {
  taskId: string;
  taskType: TaskType;
  status: TaskStatus;
  progress: number;
  progressMessage?: string;
  onRemove: (taskId: string) => void;
}

export default function TaskCard({
  taskId,
  taskType,
  status,
  progress,
  progressMessage,
  onRemove,
}: TaskCardProps) {
  const statusCfg = STATUS_CONFIG[status];

  return (
    <Card
      size="small"
      style={{ marginBottom: 12 }}
      title={
        <Space>
          {TYPE_ICONS[taskType]}
          <code style={{ fontSize: 12 }}>{taskId.slice(0, 12)}...</code>
          <Tag color={statusCfg.color} icon={statusCfg.icon}>
            {statusCfg.label}
          </Tag>
        </Space>
      }
      extra={
        <Space size="small">
          {status === "completed" && (
            <ExportButton
              taskId={taskId}
              taskType={taskType}
              formats={["docx", "pdf", "md", "txt"]}
            />
          )}
          <Button
            size="small"
            danger
            icon={<DeleteOutlined />}
            onClick={() => onRemove(taskId)}
          />
        </Space>
      }
    >
      <Progress
        percent={progress}
        size="small"
        status={
          status === "failed"
            ? "exception"
            : status === "completed"
            ? "success"
            : "active"
        }
      />
      {progressMessage && (
        <div style={{ marginTop: 8, color: "#888", fontSize: 12 }}>
          {progressMessage}
        </div>
      )}
    </Card>
  );
}
