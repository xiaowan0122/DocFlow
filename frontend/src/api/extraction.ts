import apiClient from "./client";
import type {
  TaskCreateResponse,
  TaskListResponse,
  TaskDetail,
  TaskStatusResponse,
} from "./types";

/** Submit a URL for content extraction. */
export async function extractUrl(
  url: string,
  outputFormat = "markdown",
  sessionId = "default"
): Promise<TaskCreateResponse> {
  const { data } = await apiClient.post<TaskCreateResponse>(
    "/extraction/url",
    { url, output_format: outputFormat },
    { params: { session_id: sessionId } }
  );
  return data;
}

/** List extraction tasks. */
export async function listExtractionTasks(
  sessionId = "default",
  status?: string,
  page = 1,
  pageSize = 20
): Promise<TaskListResponse> {
  const { data } = await apiClient.get<TaskListResponse>("/extraction/tasks", {
    params: { session_id: sessionId, status, page, page_size: pageSize },
  });
  return data;
}

/** Get extraction task detail. */
export async function getExtractionTask(taskId: string): Promise<TaskDetail> {
  const { data } = await apiClient.get<TaskDetail>(`/extraction/tasks/${taskId}`);
  return data;
}

/** Poll extraction task status. */
export async function getExtractionTaskStatus(
  taskId: string
): Promise<TaskStatusResponse> {
  const { data } = await apiClient.get<TaskStatusResponse>(
    `/extraction/tasks/${taskId}/status`
  );
  return data;
}

/** Get download URL for extraction result. */
export function getExtractionDownloadUrl(
  taskId: string,
  format = "markdown"
): string {
  return `/api/extraction/tasks/${taskId}/download?output_format=${format}`;
}
