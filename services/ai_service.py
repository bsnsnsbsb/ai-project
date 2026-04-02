"""AI服务 - 支持多种 AI 提供商（兼容 OpenAI 格式）"""
import os
import json
from typing import Dict, List, Optional
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# 提供商配置表 - 在 .env 中填写对应变量即可启用
PROVIDERS_CONFIG = {
    "deepseek": {
        "label":            "DeepSeek",
        "api_key_env":      "DEEPSEEK_API_KEY",
        "base_url_env":     "DEEPSEEK_BASE_URL",
        "model_env":        "DEEPSEEK_MODEL",
        "default_base_url": "https://api.deepseek.com/v1",
        "default_model":    "deepseek-chat",
    },
    "openai": {
        "label":            "OpenAI",
        "api_key_env":      "OPENAI_API_KEY",
        "base_url_env":     "OPENAI_BASE_URL",
        "model_env":        "OPENAI_MODEL",
        "default_base_url": "https://api.openai.com/v1",
        "default_model":    "gpt-4o-mini",
    },
    "zhipu": {
        "label":            "智谱 GLM",
        "api_key_env":      "ZHIPU_API_KEY",
        "base_url_env":     "ZHIPU_BASE_URL",
        "model_env":        "ZHIPU_MODEL",
        "default_base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_model":    "glm-4-flash",
    },
    "doubao": {
        "label":            "豆包",
        "api_key_env":      "DOUBAO_API_KEY",
        "base_url_env":     "DOUBAO_BASE_URL",
        "model_env":        "DOUBAO_MODEL",
        "default_base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "default_model":    "doubao-seed-2-0-mini-260215",
    },
    "custom": {
        "label":            "自定义/中转",
        "api_key_env":      "CUSTOM_API_KEY",
        "base_url_env":     "CUSTOM_BASE_URL",
        "model_env":        "CUSTOM_MODEL",
        "default_base_url": "",
        "default_model":    "",
    },
}


class AIService:
    """AI 内容生成服务，支持多提供商切换"""

    def __init__(self):
        self.current_provider = os.getenv("AI_PROVIDER", "deepseek")
        self.client = None
        self._init_client()

    def _get_cfg(self, provider):
        meta = PROVIDERS_CONFIG.get(provider, {})
        return {
            "api_key":  os.getenv(meta.get("api_key_env", ""), ""),
            "base_url": os.getenv(meta.get("base_url_env", ""), meta.get("default_base_url", "")),
            "model":    os.getenv(meta.get("model_env", ""),    meta.get("default_model", "")),
            "label":    meta.get("label", provider),
        }

    def _init_client(self):
        cfg = self._get_cfg(self.current_provider)
        if cfg["api_key"] and cfg["base_url"]:
            self.client = OpenAI(api_key=cfg["api_key"], base_url=cfg["base_url"])
            print(f"[AIService] 使用 {cfg['label']}  model={cfg['model']}")
        else:
            self.client = None
            print(f"[AIService] 警告：{self.current_provider} 未配置 API Key")

    def set_provider(self, provider):
        if provider in PROVIDERS_CONFIG:
            self.current_provider = provider
            self._init_client()

    def get_available_providers(self):
        result = []
        for key in PROVIDERS_CONFIG:
            cfg = self._get_cfg(key)
            result.append({
                "id":         key,
                "label":      cfg["label"],
                "model":      cfg["model"],
                "configured": bool(cfg["api_key"]),
                "active":     key == self.current_provider,
            })
        return result

    def chat(self, messages, temperature=0.7, max_tokens=2000):
        if not self.client:
            return self._fallback(messages[-1].get("content", "") if messages else "")
        try:
            cfg = self._get_cfg(self.current_provider)
            resp = self.client.chat.completions.create(
                model=cfg["model"],
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content
        except Exception as e:
            print(f"[AIService] 调用失败 ({self.current_provider}): {e}")
            return self._fallback(messages[-1].get("content", "") if messages else "")

    def _fallback(self, context):
        print("[AIService] 降级响应 - 请检查 .env 中的 API Key 配置")
        if any(k in context for k in ["文案", "脚本", "创作", "生成"]):
            return json.dumps({
                "title": "精彩内容即将呈现",
                "script": "【请在 .env 中配置 AI_PROVIDER 和对应的 API Key 以生成真实内容】",
                "tags": ["短视频", "内容创作"],
                "duration_estimate": "30-60秒"
            }, ensure_ascii=False)
        return "【AI 服务未配置】请在 .env 文件中填写 API Key。"

    def generate_copy(self, topic, platform="抖音", style="轻松幽默"):
        prompt = f"""你是专业的短视频文案创作者。请为以下主题创作短视频文案：
主题：{topic}
平台：{platform}
风格：{style}
要求：开头3秒有钩子，节奏紧凑，结尾引导互动。
请严格以 JSON 格式返回：{{"title": "标题", "script": "完整文案", "tags": ["标签1", "标签2"], "duration_estimate": "预计时长"}}"""
        response = self.chat([
            {"role": "system", "content": f"你是专业的{platform}短视频文案创作者，擅长{style}风格。"},
            {"role": "user", "content": prompt}
        ])
        try:
            if "{" in response:
                start = response.index("{")
                end = response.rindex("}") + 1
                result = json.loads(response[start:end])
            else:
                result = {"title": topic, "script": response, "tags": [topic]}
        except Exception:
            result = {"title": topic, "script": response, "tags": [topic]}
        result["model"] = self.current_provider
        result["platform"] = platform
        return result

    def generate_titles(self, topic, platform="抖音", count=5):
        prompt = f"为'{topic}'生成{count}个适合{platform}的吸引人标题，每行一个，不要编号。"
        response = self.chat([{"role": "user", "content": prompt}])
        return [t.strip() for t in response.strip().split("\n") if t.strip()][:count]

    def analyze_hotspot(self, hotspot_title):
        prompt = f"""分析热点话题的短视频创作潜力：{hotspot_title}
请以 JSON 格式返回：{{"analysis": "分析说明", "video_types": ["类型"], "creative_angles": ["角度1", "角度2"], "score": 80}}"""
        response = self.chat([{"role": "user", "content": prompt}])
        try:
            if "{" in response:
                start = response.index("{")
                end = response.rindex("}") + 1
                return json.loads(response[start:end])
        except Exception:
            pass
        return {"analysis": response, "video_types": ["解说类"], "creative_angles": ["蹭热点"], "score": 75}


ai_service = AIService()