import React from "react";
import { Upload } from "antd";
import { InboxOutlined } from "@ant-design/icons";
import type { RcFile, UploadProps } from "antd/es/upload";

const { Dragger } = Upload;

interface FileUploaderProps {
  accept: string;
  multiple?: boolean;
  maxCount?: number;
  onFilesSelected: (files: File[]) => void;
  hint?: string;
  children?: React.ReactNode;
}

/**
 * Reusable drag-and-drop file uploader component.
 */
export default function FileUploader({
  accept,
  multiple = false,
  maxCount,
  onFilesSelected,
  hint = "支持多种文档格式",
  children,
}: FileUploaderProps) {
  const handleBeforeUpload = (file: RcFile, fileList: RcFile[]) => {
    // Call back with all files if multiple, otherwise single
    if (multiple) {
      onFilesSelected(fileList);
    } else {
      onFilesSelected([file]);
    }
    return false; // Prevent auto-upload
  };

  const uploadProps: UploadProps = {
    accept,
    multiple,
    maxCount,
    beforeUpload: handleBeforeUpload,
    showUploadList: false,
  };

  return (
    <Dragger {...uploadProps}>
      <p className="ant-upload-drag-icon">
        <InboxOutlined />
      </p>
      <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
      <p className="ant-upload-hint">{hint}</p>
      {children}
    </Dragger>
  );
}
