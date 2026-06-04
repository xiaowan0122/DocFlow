import apiClient from "./client";
import type {
  TaskCreateResponse,
  TaskListResponse,
  TaskDetail,
  TaskStatusResponse,
  LanguagePair,
} from "./types";

/** Upload a document for translation. */
export async function uploadDocumentForTranslation(
  file: File,
  sourceLang: string,
  targetLang: string,
  outputFormat: string,
  sessionId = "default"
): Promise<TaskCreateResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("source_lang", sourceLang);
  form.append("target_lang", targetLang);
  form.append("output_format", outputFormat);
  form.append("session_id", sessionId);

  const { data } = await apiClient.post<TaskCreateResponse>(
    "/translation/document",
    form,
    { headers: { "Content-Type": "multipart/form-data" } }
  );
  return data;
}

/** Translate raw text. */
export async function translateText(
  text: string,
  sourceLang: string,
  targetLang: string,
  outputFormat = "txt",
  sessionId = "default"
): Promise<TaskCreateResponse> {
  const { data } = await apiClient.post<TaskCreateResponse>(
    "/translation/text",
    { text, source_lang: sourceLang, target_lang: targetLang, output_format: outputFormat },
    { params: { session_id: sessionId } }
  );
  return data;
}

/** List translation tasks. */
export async function listTranslationTasks(
  sessionId = "default",
  status?: string,
  page = 1,
  pageSize = 20
): Promise<TaskListResponse> {
  const { data } = await apiClient.get<TaskListResponse>("/translation/tasks", {
    params: { session_id: sessionId, status, page, page_size: pageSize },
  });
  return data;
}

/** Get a translation task detail. */
export async function getTranslationTask(taskId: string): Promise<TaskDetail> {
  const { data } = await apiClient.get<TaskDetail>(`/translation/tasks/${taskId}`);
  return data;
}

/** Poll task status (lightweight). */
export async function getTranslationTaskStatus(
  taskId: string
): Promise<TaskStatusResponse> {
  const { data } = await apiClient.get<TaskStatusResponse>(
    `/translation/tasks/${taskId}/status`
  );
  return data;
}

/** Get download URL for translation result. */
export function getTranslationDownloadUrl(taskId: string, format = "docx"): string {
  return `/api/translation/tasks/${taskId}/download?output_format=${format}`;
}

/** Detect language of text. */
export async function detectLanguage(text: string): Promise<{
  language: string;
  confidence: number;
}> {
  const { data } = await apiClient.post("/translation/detect-language", { text });
  return data;
}

/** Get supported language pairs. */
export async function getSupportedLanguages(): Promise<{ pairs: LanguagePair[] }> {
  const { data } = await apiClient.get("/config/languages");
  return data;
}
