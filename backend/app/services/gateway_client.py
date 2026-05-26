import json
import httpx
import asyncio
from typing import AsyncGenerator, Dict, Any, List, Optional, Callable
from ..utils.wsl_fs import read_profile_config, get_gateway_port_from_config, get_gateway_api_key


# 模拟响应模板（用于测试）
MOCK_RESPONSES = {
    "opening": [
        "大家好，今天我们要讨论的议题已经明确。",
        "这是一个非常重要的话题，我很高兴能参与讨论。",
        "让我们开始吧，期待听到大家的观点。"
    ],
    "default": [
        "我认为AI的发展正在加速，特别是在自然语言处理和计算机视觉领域。",
        "从技术角度来看，大语言模型的进步令人印象深刻。",
        "不过我们也需要注意AI伦理和安全问题。"
    ],
    "houfa": [
        "我同意前面的观点。AI确实在快速发展。",
        "我想补充的是，AI在医疗和教育领域的应用前景非常广阔。",
        "我们应该关注如何让AI更好地服务于人类社会。"
    ],
    "houhua": [
        "从另一个角度来看，AI的发展也带来了一些挑战。",
        "比如就业市场的变化和数据隐私问题都需要我们认真考虑。",
        "总的来说，我对AI的未来持乐观态度，但需要合理的监管。"
    ],
    "summary": [
        "感谢大家的精彩发言。让我来总结一下今天的讨论。",
        "我们讨论了AI的发展趋势、应用领域以及面临的挑战。",
        "希望大家继续关注这个重要话题，谢谢各位的参与！"
    ]
}


class GatewayClient:
    """Hermes Gateway API 客户端"""

    def __init__(self, timeout: int = 60):
        self.timeout = timeout
        self._use_mock = False  # 标记是否使用模拟响应

    async def _check_profiles_available(self) -> bool:
        """检查profiles配置是否可用"""
        try:
            config = read_profile_config("default")
            return config is not None
        except Exception:
            return False

    async def send_message(
        self,
        profile_name: str,
        message: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> AsyncGenerator[str, None]:
        """
        向指定 agent 发送消息并接收流式响应

        Args:
            profile_name: profile 名称
            message: 用户消息
            conversation_history: 对话历史（可选）

        Yields:
            流式文本片段
        """
        # 检查是否可以使用真实的Gateway
        profiles_available = await self._check_profiles_available()

        if not profiles_available:
            # 使用模拟响应
            async for chunk in self._mock_send_message(profile_name, message):
                yield chunk
            return

        # 读取 profile 配置
        config = read_profile_config(profile_name)
        if not config:
            raise ValueError(f"Profile '{profile_name}' config not found")

        # 获取 Gateway 端口
        port = get_gateway_port_from_config(config)
        if not port:
            raise ValueError(f"Profile '{profile_name}' has no gateway port configured")

        # 获取 API key
        api_key = get_gateway_api_key(config) or ""

        # 构建请求
        url = f"http://localhost:{port}/v1/chat/completions"
        headers = {
            "Content-Type": "application/json"
        }

        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        messages = conversation_history or []
        messages.append({"role": "user", "content": message})

        payload = {
            "model": "hermes-agent",
            "messages": messages,
            "stream": True,
            "temperature": 0.7,
            "max_tokens": 2000
        }

        # 发送请求并处理 SSE 流
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise Exception(f"Gateway error {response.status_code}: {error_text.decode()}")

                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data = line[6:]
                            if data == "[DONE]":
                                break

                            try:
                                chunk = json.loads(data)
                                content = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                continue

        except httpx.TimeoutException:
            raise TimeoutError(f"Agent '{profile_name}' request timed out after {self.timeout}s")
        except Exception as e:
            raise Exception(f"Failed to communicate with agent '{profile_name}': {str(e)}")

    async def _mock_send_message(
        self,
        profile_name: str,
        message: str
    ) -> AsyncGenerator[str, None]:
        """模拟发送消息（用于测试）"""
        # 根据消息内容选择合适的模拟响应
        if "议题" in message or "开场" in message or "大家好" in message:
            responses = MOCK_RESPONSES["opening"]
        elif "总结" in message:
            responses = MOCK_RESPONSES["summary"]
        else:
            # 根据agent名称选择响应
            if profile_name in MOCK_RESPONSES:
                responses = MOCK_RESPONSES[profile_name]
            else:
                responses = MOCK_RESPONSES["default"]

        # 模拟流式输出
        for response in responses:
            # 将响应分成小段模拟流式输出
            words = list(response)
            for i in range(0, len(words), 3):
                chunk = "".join(words[i:i+3])
                yield chunk
                await asyncio.sleep(0.1)  # 模拟打字延迟
            yield " "  # 添加空格分隔
            await asyncio.sleep(0.5)  # 每句话之间的延迟

    async def send_message_non_stream(
        self,
        profile_name: str,
        message: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """
        向指定 agent 发送消息并接收完整响应（非流式）

        Args:
            profile_name: profile 名称
            message: 用户消息
            conversation_history: 对话历史（可选）

        Returns:
            完整响应文本
        """
        full_response = []
        async for chunk in self.send_message(profile_name, message, conversation_history):
            full_response.append(chunk)

        return "".join(full_response)


# 全局单例
gateway_client = GatewayClient()
