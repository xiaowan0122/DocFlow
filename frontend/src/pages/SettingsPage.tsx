import { useState, useEffect } from "react";
import {
  Card,
  Typography,
  Input,
  Select,
  Button,
  message,
  Space,
  Divider,
  Tag,
} from "antd";
import {
  SaveOutlined,
  ApiOutlined,
  SettingOutlined,
  ScanOutlined,
} from "@ant-design/icons";
import apiClient from "../api/client";
import type { UserConfig } from "../api/types";

const { Title, Text, Paragraph } = Typography;

export default function SettingsPage() {
  const [config, setConfig] = useState<UserConfig>({
    preferred_translator: "libre_translate",
    preferred_ocr_engine: "paddleocr",
  });
  const [googleTranslateKey, setGoogleTranslateKey] = useState("");
  const [googleVisionKey, setGoogleVisionKey] = useState("");
  const [deeplKey, setDeeplKey] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadConfig();
  }, []);

  const loadConfig = async () => {
    try {
      const { data } = await apiClient.get<UserConfig>("/config");
      setConfig(data);
      setGoogleTranslateKey(data.google_translate_api_key || "");
      setGoogleVisionKey(data.google_vision_api_key || "");
      setDeeplKey(data.deepl_api_key || "");
    } catch {
      // Use defaults
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await apiClient.put("/config", {
        google_translate_api_key: googleTranslateKey || null,
        google_vision_api_key: googleVisionKey || null,
        deepl_api_key: deeplKey || null,
        preferred_translator: config.preferred_translator,
        preferred_ocr_engine: config.preferred_ocr_engine,
      });
      message.success("配置已保存");
    } catch {
      message.error("保存失败，请重试");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ maxWidth: 800, margin: "0 auto" }}>
      <div className="page-header">
        <Title level={3}>系统设置</Title>
        <Paragraph type="secondary">配置翻译和 OCR 服务的 API 密钥与偏好</Paragraph>
      </div>

      <Space direction="vertical" size="large" style={{ width: "100%" }}>
        {/* Translation Settings */}
        <Card
          title={
            <span>
              <ApiOutlined /> 翻译服务
            </span>
          }
        >
          <div style={{ marginBottom: 16 }}>
            <Text strong>首选翻译引擎</Text>
            <Select
              value={config.preferred_translator}
              onChange={(v) => setConfig((c) => ({ ...c, preferred_translator: v }))}
              options={[
                { value: "libre_translate", label: "LibreTranslate (本地免费)" },
                { value: "google_translate", label: "Google Translate (云端)" },
                { value: "deepl", label: "DeepL (云端)" },
              ]}
              style={{ width: 280, marginLeft: 12 }}
            />
            <Tag color="green" style={{ marginLeft: 8 }}>
              当前默认
            </Tag>
          </div>
          <Divider />
          <Space direction="vertical" style={{ width: "100%" }} size="middle">
            <div>
              <Text strong>Google Translate API Key</Text>
              <Input.Password
                value={googleTranslateKey}
                onChange={(e) => setGoogleTranslateKey(e.target.value)}
                placeholder="输入 Google Cloud Translation API 密钥"
                style={{ marginTop: 4 }}
              />
            </div>
            <div>
              <Text strong>DeepL API Key</Text>
              <Input.Password
                value={deeplKey}
                onChange={(e) => setDeeplKey(e.target.value)}
                placeholder="输入 DeepL API 密钥"
                style={{ marginTop: 4 }}
              />
            </div>
          </Space>
        </Card>

        {/* OCR Settings */}
        <Card
          title={
            <span>
              <ScanOutlined /> OCR 服务
            </span>
          }
        >
          <div style={{ marginBottom: 16 }}>
            <Text strong>首选 OCR 引擎</Text>
            <Select
              value={config.preferred_ocr_engine}
              onChange={(v) =>
                setConfig((c) => ({ ...c, preferred_ocr_engine: v }))
              }
              options={[
                { value: "paddleocr", label: "PaddleOCR (本地免费)" },
                { value: "google_vision", label: "Google Vision OCR (云端)" },
              ]}
              style={{ width: 280, marginLeft: 12 }}
            />
          </div>
          <Divider />
          <div>
            <Text strong>Google Vision API Key</Text>
            <Input.Password
              value={googleVisionKey}
              onChange={(e) => setGoogleVisionKey(e.target.value)}
              placeholder="输入 Google Cloud Vision API 密钥"
              style={{ marginTop: 4 }}
            />
          </div>
        </Card>

        <Button
          type="primary"
          size="large"
          icon={<SaveOutlined />}
          onClick={handleSave}
          loading={saving}
          block
        >
          保存设置
        </Button>
      </Space>
    </div>
  );
}
