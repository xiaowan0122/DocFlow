import { create } from "zustand";
import type { TaskType, TaskStatus } from "../api/types";

export interface TrackedTask {
  taskId: string;
  taskType: TaskType;
  status: TaskStatus;
  progress: number;
  progressMessage?: string;
  createdAt: string;
}

interface TaskStore {
  tasks: TrackedTask[];
  addTask: (task: TrackedTask) => void;
  updateTask: (taskId: string, updates: Partial<TrackedTask>) => void;
  removeTask: (taskId: string) => void;
  getActiveTasks: () => TrackedTask[];
}

export const useTaskStore = create<TaskStore>((set, get) => ({
  tasks: [],
  addTask: (task) =>
    set((s) => ({ tasks: [task, ...s.tasks.slice(0, 99)] })),
  updateTask: (taskId, updates) =>
    set((s) => ({
      tasks: s.tasks.map((t) =>
        t.taskId === taskId ? { ...t, ...updates } : t
      ),
    })),
  removeTask: (taskId) =>
    set((s) => ({ tasks: s.tasks.filter((t) => t.taskId !== taskId) })),
  getActiveTasks: () =>
    get().tasks.filter((t) =>
      ["pending", "queued", "processing"].includes(t.status)
    ),
}));
