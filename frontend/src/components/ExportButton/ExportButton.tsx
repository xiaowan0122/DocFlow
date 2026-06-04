import { Button, Dropdown } from "antd";
import { DownloadOutlined } from "@ant-design/icons";
import type { TaskType } from "../../api/types";
import { getTranslationDownloadUrl } from "../../api/translation";
import { getOcrDownloadUrl } from "../../api/ocr";
import { getExtractionDownloadUrl } from "../../api/extraction";

interface ExportButtonProps {
  taskId: string;
  taskType: TaskType;
  formats?: string[];
}

const FORMAT_LABELS: Record<string, string> = {
  docx: "Word (.docx)",
  pdf: "PDF (.pdf)",
  md: "Markdown (.md)",
  txt: "纯文本 (.txt)",
  markdown: "Markdown (.md)",
};

function getDownloadUrl(taskType: TaskType, taskId: string, format: string): string {
  switch (taskType) {
    case "translation":
      return getTranslationDownloadUrl(taskId, format);
    case "ocr":
      return getOcrDownloadUrl(taskId, format);
    case "extraction":
      return getExtractionDownloadUrl(taskId, format);
    default:
      return "#";
  }
}

export default function ExportButton({
  taskId,
  taskType,
  formats = ["docx", "pdf", "md", "txt"],
}: ExportButtonProps) {
  const menuItems = formats.map((fmt) => ({
    key: fmt,
    label: (
      <a href={getDownloadUrl(taskType, taskId, fmt)} target="_blank" rel="noopener noreferrer">
        {FORMAT_LABELS[fmt] || fmt}
      </a>
    ),
  }));

  return (
    <Dropdown menu={{ items: menuItems }} trigger={["click"]}>
      <Button type="primary" icon={<DownloadOutlined />}>
        导出结果
      </Button>
    </Dropdown>
  );
}
