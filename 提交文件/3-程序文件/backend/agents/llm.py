"""LLM 客户端：OpenAI 兼容接口，未配置 key 时进入离线演示模式。"""
import httpx

from backend import config


class LLMClient:
    def __init__(self) -> None:
        self.reload()

    def reload(self) -> None:
        self.api_key = config.llm_api_key()
        self.base_url = config.llm_base_url()
        self.model = config.llm_model()
        self.available = bool(self.api_key and self.base_url)

    def chat(self, messages: list[dict], temperature: float = 0.3, max_tokens: int = 1024) -> str | None:
        if not self.available:
            return None
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
                timeout=config.LLM_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return content.strip() if isinstance(content, str) else None
        except Exception as exc:  # noqa: BLE001 - 网络/额度等异常一律降级离线模式
            print(f"[llm] 调用失败，降级离线模式: {exc}")
            return None
