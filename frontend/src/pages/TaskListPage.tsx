import { useState } from "react";
import {
  Card,
  Typography,
  Table,
  Tag,
  Progress,
  Space,
  Select,
  Button,
} from "antd";
import {
  CheckCircleOutlined,
  SyncOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  DeleteOutlined,
  DownloadOutlined,
} from "@ant-design/icons";
import { useTaskStore } from "../store";
import type { TaskType, TaskStatus } from "../api/types";
import ExportButton from "../components/ExportButton/ExportButton";

const { Title } = Typography;

const STATUS_CONFIG: Record<
  TaskStatus,
  { color: string; icon: React.ReactNode; label: string }
> = {
  pending: { color: "default", icon: <ClockCircleOutlined />, label: "等待中" },
  queued: { color: "processing", icon: <ClockCircleOutlined />, label: "已排队" },
  processing: { color: "processing", icon: <SyncOutlined spin />, label: "处理中" },
  completed: { color: "success", icon: <CheckCircleOutlined />, label: "已完成" },
  failed: { color: "error", icon: <CloseCircleOutlined />, label: "失败" },
  cancelled: { color: "warning", icon: <CloseCircleOutlined />, label: "已取消" },
};

const TYPE_LABELS: Record<TaskType, string> = {
  translation: "翻译",
  ocr: "OCR",
  extraction: "提取",
};

export default function TaskListPage() {
  const { tasks, removeTask } = useTaskStore();
  const [filterType, setFilterType] = useState<string>("all");
  const [filterStatus, setFilterStatus] = useState<string>("all");

  const filteredTasks = tasks.filter((t) => {
    if (filterType !== "all" && t.taskType !== filterType) return false;
    if (filterStatus !== "all" && t.status !== filterStatus) return false;
    return true;
  });

  const columns = [
    {
      title: "任务 ID",
      dataIndex: "taskId",
      key: "taskId",
      render: (id: string) => (
        <code style={{ fontSize: 12 }}>{id.slice(0, 12)}...</code>
      ),
    },
    {
      title: "类型",
      dataIndex: "taskType",
      key: "taskType",
      width: 80,
      render: (type: TaskType) => (
        <Tag>{TYPE_LABELS[type] || type}</Tag>
      ),
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 100,
      render: (status: TaskStatus) => {
        const cfg = STATUS_CONFIG[status];
        return (
          <Tag color={cfg.color} icon={cfg.icon}>
            {cfg.label}
          </Tag>
        );
      },
    },
    {
      title: "进度",
      key: "progress",
      width: 200,
      render: (_: unknown, record: { progress: number; status: string }) => (
        <Progress
          percent={record.progress}
          size="small"
          status={
            record.status === "failed"
              ? "exception"
              : record.status === "completed"
              ? "success"
              : "active"
          }
        />
      ),
    },
    {
      title: "信息",
      dataIndex: "progressMessage",
      key: "message",
      ellipsis: true,
    },
    {
      title: "创建时间",
      dataIndex: "createdAt",
      key: "createdAt",
      width: 160,
      render: (d: string) => new Date(d).toLocaleString("zh-CN"),
    },
    {
      title: "操作",
      key: "actions",
      width: 160,
      render: (_: unknown, record: { taskId: string; taskType: TaskType; status: string }) => (
        <Space size="small">
          {record.status === "completed" && (
            <ExportButton
              taskId={record.taskId}
              taskType={record.taskType}
              formats={["docx", "pdf", "md", "txt"]}
            />
          )}
          <Button
            size="small"
            danger
            icon={<DeleteOutlined />}
            onClick={() => removeTask(record.taskId)}
          />
        </Space>
      ),
    },
  ];

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto" }}>
      <div className="page-header">
        <Title level={3}>任务列表</Title>
      </div>

      <Card>
        <Space style={{ marginBottom: 16 }} size="middle" wrap>
          <Select
            value={filterType}
            onChange={setFilterType}
            options={[
              { value: "all", label: "全部类型" },
              { value: "translation", label: "翻译" },
              { value: "ocr", label: "OCR" },
              { value: "extraction", label: "提取" },
            ]}
            style={{ width: 130 }}
          />
          <Select
            value={filterStatus}
            onChange={setFilterStatus}
            options={[
              { value: "all", label: "全部状态" },
              { value: "pending", label: "等待中" },
              { value: "queued", label: "已排队" },
              { value: "processing", label: "处理中" },
              { value: "completed", label: "已完成" },
              { value: "failed", label: "失败" },
            ]}
            style={{ width: 130 }}
          />
        </Space>

        <Table
          columns={columns}
          dataSource={filteredTasks}
          rowKey="taskId"
          pagination={{ pageSize: 15, showSizeChanger: false }}
          locale={{ emptyText: "暂无任务。去上方菜单开始使用吧！" }}
          size="small"
        />
      </Card>
    </div>
  );
}
