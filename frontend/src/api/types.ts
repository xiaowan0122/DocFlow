/** Shared API types for DocFlow frontend. */

export type TaskType = "translation" | "ocr" | "extraction";

export type TaskStatus =
  | "pending"
  | "queued"
  | "processing"
  | "completed"
  | "failed"
  | "cancelled";

export interface TaskSummary {
  id: string;
  task_type: TaskType;
  status: TaskStatus;
  progress: number;
  progress_message?: string;
  created_at: string;
  completed_at?: string;
}

export interface TaskDetail {
  id: string;
  task_type: TaskType;
  status: TaskStatus;
  progress: number;
  progress_message?: string;
  input_params: Record<string, unknown>;
  output_metadata?: Record<string, unknown>;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  error_message?: string;
  retry_count: number;
}

export interface TaskStatusResponse {
  status: TaskStatus;
  progress: number;
  progress_message?: string;
}

export interface TaskCreateResponse {
  task_id: string;
  status: string;
}

export interface TaskListResponse {
  items: TaskSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface LanguagePair {
  source: string;
  target: string;
  label: string;
}

export interface UserConfig {
  google_translate_api_key?: string;
  google_vision_api_key?: string;
  deepl_api_key?: string;
  preferred_translator: string;
  preferred_ocr_engine: string;
}
