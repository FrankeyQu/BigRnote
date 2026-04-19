"""
MiniMax API 客户端
支持：文本对话、流式输出、图片理解、网络搜索
"""
from __future__ import annotations

import json
import httpx
from typing import Dict, List, Optional, Any, AsyncIterator, Union
from dataclasses import dataclass
import logging

logger = logging.getLogger("bigrnote.minimax")


@dataclass
class Message:
    """消息"""
    role: str
    content: Union[str, List[Dict]]


@dataclass
class ChatResponse:
    """对话响应"""
    content: str
    thinking: Optional[str] = None
    usage: Optional[Dict] = None
    model: str = "MiniMax-M2.7-highspeed"


@dataclass
class StreamChunk:
    """流式响应块"""
    type: str  # content/thinking/usage/done
    content: str = ""


class MiniMaxClient:
    """
    MiniMax API 客户端

    基于 Anthropic API 兼容模式
    支持：MiniMax-M2.7-highspeed 模型
    """

    BASE_URL = "https://api.minimaxi.com/anthropic"
    MODEL = "MiniMax-M2.7-highspeed"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            },
            timeout=120.0
        )

    async def close(self):
        await self.client.aclose()

    async def chat(
        self,
        messages: List[Dict[str, str]],
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        thinking_enabled: bool = False,
    ) -> ChatResponse:
        """
        发送对话请求

        参数：
        - messages: 消息列表 [{"role": "user", "content": "..."}]
        - system: 系统提示词
        - max_tokens: 最大生成token数
        - temperature: 温度参数 (0-1)
        - thinking_enabled: 是否启用思考模式
        """
        payload = {
            "model": self.MODEL,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages,
        }

        if system:
            payload["system"] = system

        if thinking_enabled:
            payload["thinking"] = {
                "type": "enabled",
                "budget_tokens": 8192
            }

        try:
            response = await self.client.post("/v1/messages", json=payload)
            response.raise_for_status()
            data = response.json()

            content = ""
            thinking = None

            for block in data.get("content", []):
                if block.get("type") == "text":
                    content = block.get("text", "")
                elif block.get("type") == "thinking":
                    thinking = block.get("thinking", "")

            return ChatResponse(
                content=content,
                thinking=thinking,
                usage=data.get("usage", {}),
                model=data.get("model", self.MODEL)
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"MiniMax API错误: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"MiniMax API异常: {e}")
            raise

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> AsyncIterator[StreamChunk]:
        """
        流式对话请求

        返回：
        - AsyncIterator[StreamChunk]
        """
        payload = {
            "model": self.MODEL,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages,
            "stream": True
        }

        if system:
            payload["system"] = system

        try:
            async with self.client.stream("POST", "/v1/messages", json=payload) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue

                    data_str = line[6:]
                    if data_str == "[DONE]":
                        yield StreamChunk(type="done")
                        break

                    try:
                        data = json.loads(data_str)
                        event_type = data.get("type")

                        if event_type == "content_block_start":
                            content_type = data.get("content_block", {}).get("type")
                            if content_type == "thinking":
                                yield StreamChunk(type="thinking_start")
                            else:
                                yield StreamChunk(type="content_start")

                        elif event_type == "content_block_delta":
                            delta = data.get("delta", {})
                            if "thinking" in delta:
                                yield StreamChunk(type="thinking", content=delta["thinking"])
                            elif "text" in delta:
                                yield StreamChunk(type="content", content=delta["text"])

                        elif event_type == "message_delta":
                            usage = data.get("usage", {})
                            yield StreamChunk(
                                type="usage",
                                content=json.dumps({
                                    "output_tokens": usage.get("output_tokens", 0),
                                    "total_tokens": usage.get("total_tokens", 0)
                                })
                            )

                    except json.JSONDecodeError:
                        continue

        except Exception as e:
            logger.error(f"MiniMax流式API异常: {e}")
            raise

    async def understand_image(
        self,
        image_url: str,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: int = 4096,
    ) -> ChatResponse:
        """
        图片理解

        参数：
        - image_url: 图片URL或本地文件路径
        - prompt: 对图片的提问
        - system: 系统提示词
        """
        content = [
            {
                "type": "image",
                "source": {
                    "type": "url",
                    "url": image_url
                }
            },
            {
                "type": "text",
                "text": prompt
            }
        ]

        messages = [{"role": "user", "content": content}]

        return await self.chat(
            messages=messages,
            system=system or "你是一个专业的图片分析助手，请详细分析用户提供的图片。",
            max_tokens=max_tokens,
            temperature=0.3
        )

    async def web_search(
        self,
        query: str,
        system: Optional[str] = None,
        max_tokens: int = 2048,
    ) -> Dict[str, Any]:
        """
        网络搜索

        参数：
        - query: 搜索查询词
        """
        content = [
            {
                "type": "tool_use",
                "name": "web_search",
                "input": {"query": query}
            }
        ]

        messages = [{"role": "user", "content": content}]

        result = await self.chat(
            messages=messages,
            system=system or "你是一个专业的网络搜索助手，请使用web_search工具进行搜索。",
            max_tokens=max_tokens,
            temperature=0.3
        )

        try:
            if "```json" in result.content:
                start = result.content.find("```json") + 7
                end = result.content.find("```", start)
                return json.loads(result.content[start:end])
            return {"result": result.content}
        except:
            return {"result": result.content}

    async def batch_chat(
        self,
        requests: List[Dict[str, Any]]
    ) -> List[ChatResponse]:
        """
        批量对话（并发执行）
        """
        import asyncio

        async def single_chat(req: Dict[str, Any]) -> ChatResponse:
            return await self.chat(
                messages=req.get("messages", []),
                system=req.get("system"),
                max_tokens=req.get("max_tokens", 4096),
                temperature=req.get("temperature", 0.7),
                thinking_enabled=req.get("thinking_enabled", False),
            )

        tasks = [single_chat(req) for req in requests]
        return await asyncio.gather(*tasks, return_exceptions=True)


class DiagnosisLLMAnalyzer:
    """
    诊断用LLM分析器
    基于MiniMax API
    """

    def __init__(self, api_key: str):
        self.client = MiniMaxClient(api_key)

    async def close(self):
        await self.client.close()

    async def analyze_title(
        self,
        title: str,
        tags: List[str],
        content_summary: str = ""
    ) -> Dict:
        """分析标题"""
        from app.agents.llm_prompts import TitleAnalysisPrompt

        prompt = TitleAnalysisPrompt.build(title, tags, content_summary)

        result = await self.client.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system=prompt["system"],
            temperature=0.3
        )

        return self._parse_json_response(result.content)

    async def analyze_content(
        self,
        title: str,
        content: str,
        tags: List[str]
    ) -> Dict:
        """分析内容"""
        from app.agents.llm_prompts import ContentAnalysisPrompt

        prompt = ContentAnalysisPrompt.build(title, content, tags)

        result = await self.client.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system=prompt["system"],
            temperature=0.3
        )

        return self._parse_json_response(result.content)

    async def analyze_tags(
        self,
        title: str,
        content_summary: str = "",
        tags: List[str] = None
    ) -> Dict:
        """分析标签"""
        from app.agents.llm_prompts import TagAnalysisPrompt

        prompt = TagAnalysisPrompt.build(title, content_summary, tags or [])

        result = await self.client.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system=prompt["system"],
            temperature=0.3
        )

        return self._parse_json_response(result.content)

    async def analyze_account(self, account_data: Dict) -> Dict:
        """分析账号"""
        from app.agents.llm_prompts import AccountAnalysisPrompt

        prompt = AccountAnalysisPrompt.build(account_data)

        result = await self.client.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system=prompt["system"],
            temperature=0.3
        )

        return self._parse_json_response(result.content)

    async def comprehensive_diagnosis(
        self,
        title: str,
        content: str,
        tags: List[str],
        interaction_data: Dict
    ) -> Dict:
        """综合诊断"""
        from app.agents.llm_prompts import ComprehensiveDiagnosisPrompt

        prompt = ComprehensiveDiagnosisPrompt.build(
            title, content, tags, interaction_data
        )

        result = await self.client.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system=prompt["system"],
            temperature=0.5,
            thinking_enabled=True
        )

        diagnosis = self._parse_json_response(result.content)

        if result.thinking:
            diagnosis["thinking"] = result.thinking

        return diagnosis

    async def understand_cover(
        self,
        image_url: str,
        prompt: Optional[str] = None
    ) -> Dict:
        """
        理解封面图片

        参数：
        - image_url: 封面图片URL
        - prompt: 自定义分析提示
        """
        default_prompt = prompt or """请分析这张小红书封面图片：

1. 封面构图如何？重点信息在哪里？
2. 文字内容是什么？是否清晰可见？
3. 色彩搭配如何？视觉效果怎么样？
4. 是否有人物？人物表情和姿态如何？
5. 整体吸引力评分（0-100）
6. 存在的问题和优化建议

请用JSON格式返回分析结果。"""

        result = await self.client.understand_image(
            image_url=image_url,
            prompt=default_prompt
        )

        return self._parse_json_response(result.content)

    async def generate_optimization(
        self,
        title: str,
        content: str,
        diagnosis: Dict
    ) -> Dict:
        """生成优化方案"""
        system = """你是一个专业的小红书内容优化专家。

根据诊断结果，生成具体的优化方案：
1. 标题优化建议
2. 内容优化建议
3. 标签优化建议
4. 完整的优化后版本

请用JSON格式返回。"""

        user_content = f"""当前内容：
标题：{title}
正文：{content[:500]}

诊断结果：
{json.dumps(diagnosis, ensure_ascii=False, indent=2)}

请生成优化后的版本和改进建议。"""

        result = await self.client.chat(
            messages=[{"role": "user", "content": user_content}],
            system=system,
            temperature=0.7
        )

        return self._parse_json_response(result.content)

    @staticmethod
    def _parse_json_response(response: str) -> Dict:
        """解析JSON响应"""
        import re

        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        return {
            "error": "JSON解析失败",
            "raw_response": response[:500] if response else ""
        }
