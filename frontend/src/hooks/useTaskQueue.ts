import { useMemo } from "react";
import { useTaskStore } from "../store";

/**
 * Hook for accessing the task queue state — counts and active tasks.
 */
export function useTaskQueue() {
  const tasks = useTaskStore((s) => s.tasks);

  const activeTasks = useMemo(
    () => tasks.filter((t) =>
      ["pending", "queued", "processing"].includes(t.status)
    ),
    [tasks]
  );

  const completedTasks = useMemo(
    () => tasks.filter((t) => t.status === "completed"),
    [tasks]
  );

  const failedTasks = useMemo(
    () => tasks.filter((t) => t.status === "failed"),
    [tasks]
  );

  return {
    allTasks: tasks,
    activeTasks,
    completedTasks,
    failedTasks,
    activeCount: activeTasks.length,
    completedCount: completedTasks.length,
    failedCount: failedTasks.length,
    totalCount: tasks.length,
  };
}
