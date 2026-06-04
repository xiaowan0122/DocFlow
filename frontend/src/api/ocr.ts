import apiClient from "./client";
import type {
  TaskCreateResponse,
  TaskListResponse,
  TaskDetail,
  TaskStatusResponse,
} from "./types";

/** Upload files for batch OCR. */
export async function uploadBatchOcr(
  files: File[],
  outputFormat = "docx",
  preserveLayout = true,
  sourceLanguage = "auto",
  sessionId = "default"
): Promise<TaskCreateResponse> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  form.append("output_format", outputFormat);
  form.append("preserve_layout", String(preserveLayout));
  form.append("source_language", sourceLanguage);
  form.append("session_id", sessionId);

  const { data } = await apiClient.post<TaskCreateResponse>("/ocr/batch", form, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 120000,
  });
  return data;
}

/** List OCR tasks. */
export async function listOcrTasks(
  sessionId = "default",
  status?: string,
  page = 1,
  pageSize = 20
): Promise<TaskListResponse> {
  const { data } = await apiClient.get<TaskListResponse>("/ocr/tasks", {
    params: { session_id: sessionId, status, page, page_size: pageSize },
  });
  return data;
}

/** Get OCR task detail. */
export async function getOcrTask(taskId: string): Promise<TaskDetail> {
  const { data } = await apiClient.get<TaskDetail>(`/ocr/tasks/${taskId}`);
  return data;
}

/** Poll OCR task status. */
export async function getOcrTaskStatus(taskId: string): Promise<TaskStatusResponse> {
  const { data } = await apiClient.get<TaskStatusResponse>(
    `/ocr/tasks/${taskId}/status`
  );
  return data;
}

/** Get download URL for OCR result. */
export function getOcrDownloadUrl(taskId: string, format = "docx"): string {
  return `/api/ocr/tasks/${taskId}/download?output_format=${format}`;
}
