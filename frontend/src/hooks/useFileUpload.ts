import { useState, useCallback } from "react";
import type { RcFile } from "antd/es/upload";

export interface UploadFileState {
  file: File;
  name: string;
  size: number;
  progress: number;
  status: "pending" | "uploading" | "done" | "error";
  error?: string;
}

/**
 * Hook for managing file upload state and drag-and-drop.
 */
export function useFileUpload(acceptFormats: string, maxSizeMB = 100) {
  const [files, setFiles] = useState<UploadFileState[]>([]);

  const addFiles = useCallback(
    (newFiles: File[]) => {
      const maxSize = maxSizeMB * 1024 * 1024;

      const validated = newFiles
        .filter((f) => {
          if (f.size > maxSize) {
            console.warn(`File ${f.name} exceeds size limit of ${maxSizeMB}MB`);
            return false;
          }
          return true;
        })
        .map((f) => ({
          file: f,
          name: f.name,
          size: f.size,
          progress: 0,
          status: "pending" as const,
        }));

      setFiles((prev) => [...prev, ...validated]);
      return validated;
    },
    [maxSizeMB]
  );

  const updateFileProgress = useCallback(
    (name: string, progress: number, status: UploadFileState["status"]) => {
      setFiles((prev) =>
        prev.map((f) => (f.name === name ? { ...f, progress, status } : f))
      );
    },
    []
  );

  const removeFile = useCallback((name: string) => {
    setFiles((prev) => prev.filter((f) => f.name !== name));
  }, []);

  const clearFiles = useCallback(() => {
    setFiles([]);
  }, []);

  const beforeUpload = useCallback(
    (file: RcFile) => {
      addFiles([file]);
      return false; // Prevent auto-upload; we handle manually
    },
    [addFiles]
  );

  return {
    files,
    addFiles,
    updateFileProgress,
    removeFile,
    clearFiles,
    beforeUpload,
  };
}
