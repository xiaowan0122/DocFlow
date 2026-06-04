import { create } from "zustand";
import type { UserConfig } from "../api/types";

interface ConfigStore {
  config: UserConfig;
  setConfig: (config: UserConfig) => void;
  updateConfig: (partial: Partial<UserConfig>) => void;
}

export const useConfigStore = create<ConfigStore>((set) => ({
  config: {
    preferred_translator: "libre_translate",
    preferred_ocr_engine: "paddleocr",
  },
  setConfig: (config) => set({ config }),
  updateConfig: (partial) =>
    set((s) => ({ config: { ...s.config, ...partial } })),
}));
