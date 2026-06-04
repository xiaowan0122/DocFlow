import { useEffect, useRef } from "react";
import { useTaskStore } from "../store";
import { getTranslationTaskStatus } from "../api/translation";
import { getOcrTaskStatus } from "../api/ocr";
import { getExtractionTaskStatus } from "../api/extraction";
import type { TaskType, TaskStatusResponse } from "../api/types";

type StatusFetcher = (taskId: string) => Promise<TaskStatusResponse>;

const fetchers: Record<TaskType, StatusFetcher> = {
  translation: getTranslationTaskStatus,
  ocr: getOcrTaskStatus,
  extraction: getExtractionTaskStatus,
};

/**
 * Polls all active (pending/queued/processing) tasks every 2 seconds.
 * Stops when no active tasks remain.
 */
export function useTaskPolling() {
  const { tasks, updateTask } = useTaskStore();
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    const activeTasks = tasks.filter((t) =>
      ["pending", "queued", "processing"].includes(t.status)
    );

    if (activeTasks.length === 0) {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      return;
    }

    const poll = async () => {
      for (const task of activeTasks) {
        const fetcher = fetchers[task.taskType];
        if (!fetcher) continue;
        try {
          const status = await fetcher(task.taskId);
          updateTask(task.taskId, {
            status: status.status,
            progress: status.progress,
            progressMessage: status.progress_message,
          });
        } catch {
          // Ignore polling errors; will retry next interval
        }
      }
    };

    // Poll immediately, then every 2 seconds
    poll();
    intervalRef.current = setInterval(poll, 2000);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [tasks, updateTask]);
}
