import type { ThemeConfig } from "antd";

export const theme: ThemeConfig = {
  token: {
    colorPrimary: "#1a73e8",
    colorSuccess: "#34a853",
    colorWarning: "#fbbc04",
    colorError: "#ea4335",
    colorInfo: "#4285f4",
    borderRadius: 8,
    fontFamily:
      "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans SC', sans-serif",
  },
  components: {
    Layout: {
      headerBg: "#ffffff",
      siderBg: "#f8f9fa",
    },
  },
};
