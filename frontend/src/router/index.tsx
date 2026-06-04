import { createBrowserRouter } from "react-router-dom";
import App from "../App";
import Dashboard from "../pages/Dashboard";
import TranslationPage from "../pages/TranslationPage";
import OcrPage from "../pages/OcrPage";
import ExtractionPage from "../pages/ExtractionPage";
import TaskListPage from "../pages/TaskListPage";
import SettingsPage from "../pages/SettingsPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <App />,
    children: [
      { index: true, element: <Dashboard /> },
      { path: "translation", element: <TranslationPage /> },
      { path: "ocr", element: <OcrPage /> },
      { path: "extraction", element: <ExtractionPage /> },
      { path: "tasks", element: <TaskListPage /> },
      { path: "settings", element: <SettingsPage /> },
    ],
  },
]);
