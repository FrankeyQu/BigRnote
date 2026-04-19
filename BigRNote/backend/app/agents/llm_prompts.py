"""
LLM 分析 Prompt 模板
用于标题分析、内容分析、标签分析
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any


class TitleAnalysisPrompt:
    """标题分析 Prompt"""

    SYSTEM_PROMPT = """你是一位专注于小红书内容优化的资深编辑，精通爆款标题的创作规律。

分析维度（每个维度给出0-100分）：
1. 痛点词命中 - 是否包含用户痛点/需求关键词
2. 数字钩子 - 是否使用具体数字吸引点击
3. 悬念设置 - 是否制造好奇心或悬念
4. 情感词 - 是否触发情感反应
5. 效果承诺 - 是否有明确的效果/结果承诺
6. 关键词密度 - 关键词密度是否在2.3%-3.5%最佳区间
7. 长度评分 - 11-19字为最佳区间

标题类型分类：
- 数字型：使用具体数字
- 痛点型：解决用户问题
- 悬念型：制造好奇心
- 结果型：承诺明确结果
- 情感型：触发情感共鸣

输出要求：
- 给出综合吸引力评分
- 识别当前标题的核心问题
- 提供具体的优化建议
- 给出改进后的标题示例"""

    USER_PROMPT_TEMPLATE = """请分析以下小红书标题：

标题: "{title}"
标签: {tags}
内容简介: {content_summary}

请从以下维度评分（0-100分）：
1. pain_point_score - 痛点词命中度
2. number_score - 数字钩子强度
3. suspense_score - 悬念设置评分
4. emotion_score - 情感词评分
5. promise_score - 效果承诺强度
6. keyword_density - 关键词密度
7. length_score - 长度评分
8. attraction_score - 综合吸引力评分

并输出JSON格式：
{{
    "type": "标题类型",
    "pain_point_score": 0-100,
    "number_score": 0-100,
    "suspense_score": 0-100,
    "emotion_score": 0-100,
    "promise_score": 0-100,
    "keyword_density": 0-100,
    "length_score": 0-100,
    "attraction_score": 0-100,
    "issues": ["问题1", "问题2"],
    "suggestions": ["建议1", "建议2"],
    "improved_titles": ["改进标题1", "改进标题2"]
}}"""

    @classmethod
    def build(cls, title: str, tags: List[str], content_summary: str = "") -> Dict[str, str]:
        """构建Prompt"""
        return {
            "system": cls.SYSTEM_PROMPT,
            "user": cls.USER_PROMPT_TEMPLATE.format(
                title=title,
                tags=", ".join(tags[:5]) if tags else "无",
                content_summary=content_summary[:100] if content_summary else "无"
            )
        }


class ContentAnalysisPrompt:
    """内容分析 Prompt"""

    SYSTEM_PROMPT = """你是一位专业的小红书内容质量评估专家，擅长分析内容的价值和信息密度。

分析维度（每个维度给出0-100分）：
1. 信息密度 - 干货占比是否>60%，单位信息量
2. 原创性 - 内容独特程度，是否有AI生成感
3. 场景化程度 - 是否有具体场景描述，增加代入感
4. 利他性 - 是否为读者提供实用价值
5. 信任建立 - 是否通过个人经历增加可信度
6. 内容结构 - 段落层次是否清晰
7. 可读性 - 文字流畅度，句子长度适中
8. 情感共鸣 - 能否引发读者情感反应
9. 开头钩子 - 开头是否能抓住读者
10. 结尾CTA - 结尾是否有清晰的行动号召

优质内容标准：
- 开头3行内出现"钩子"
- 使用emoji和分段增加可读性
- 适当使用数字和列表
- 包含个人经历或案例
- 结尾有互动引导"""

    USER_PROMPT_TEMPLATE = """请分析以下小红书笔记内容：

标题: "{title}"
正文: {content}
标签: {tags}

请从以下维度评分（0-100分）：
1. info_density - 信息密度（干货占比）
2. originality - 原创性评分
3. scene_score - 场景化程度
4. altruism_score - 利他性评分
5. trust_score - 信任建立指数
6. structure_score - 内容结构评分
7. readability - 可读性评分
8. emotion_score - 情感共鸣评分
9. hook_score - 开头钩子评分
10. cta_score - 结尾CTA评分

并输出JSON格式：
{{
    "info_density": 0-100,
    "originality": 0-100,
    "scene_score": 0-100,
    "altruism_score": 0-100,
    "trust_score": 0-100,
    "structure_score": 0-100,
    "readability": 0-100,
    "emotion_score": 0-100,
    "hook_score": 0-100,
    "cta_score": 0-100,
    "issues": ["问题1", "问题2", "问题3"],
    "suggestions": ["建议1", "建议2", "建议3"]
}}"""

    @classmethod
    def build(cls, title: str, content: str, tags: List[str]) -> Dict[str, str]:
        """构建Prompt"""
        return {
            "system": cls.SYSTEM_PROMPT,
            "user": cls.USER_PROMPT_TEMPLATE.format(
                title=title,
                content=content[:2000] if content else "",
                tags=", ".join(tags[:5]) if tags else "无"
            )
        }


class TagAnalysisPrompt:
    """标签分析 Prompt"""

    SYSTEM_PROMPT = """你是一位精通小红书标签策略的营销专家。

标签分析维度：
1. 爆炸词检测 - 是否包含年度热点/爆炸词
2. 热点标签 - 是否使用当前热门话题
3. 竞争程度 - 标签下的内容竞争激烈程度
4. 匹配度 - 标签与内容的相关性
5. 多样性 - 标签覆盖的广度

重要规则：
- 标签最多5个，超过会降权
- 应包含1-2个热点标签
- 应有精准的垂直细分标签
- 避免过于宽泛的标签"""

    USER_PROMPT_TEMPLATE = """请分析以下小红书笔记的标签策略：

标题: "{title}"
内容摘要: {content_summary}
当前标签: {tags}

请分析：
1. explosion_score - 爆炸词检测（是否包含热点词）
2. hot_score - 热点标签使用（0-100分）
3. competition_level - 竞争程度（low/medium/high）
4. match_score - 内容标签匹配度（0-100分）
5. diversity - 标签多样性（0-100分）

并输出JSON格式：
{{
    "explosion_score": 0-100,
    "hot_score": 0-100,
    "competition_level": "low/medium/high",
    "match_score": 0-100,
    "diversity": 0-100,
    "issues": ["问题1", "问题2"],
    "suggestions": ["建议1", "建议2"],
    "recommended_tags": ["推荐标签1", "推荐标签2", "推荐标签3"]
}}"""

    @classmethod
    def build(
        cls,
        title: str,
        content_summary: str = "",
        tags: List[str] = None
    ) -> Dict[str, str]:
        """构建Prompt"""
        return {
            "system": cls.SYSTEM_PROMPT,
            "user": cls.USER_PROMPT_TEMPLATE.format(
                title=title,
                content_summary=content_summary[:200] if content_summary else "无",
                tags=", ".join(tags) if tags else "无"
            )
        }


class AccountAnalysisPrompt:
    """账号分析 Prompt"""

    SYSTEM_PROMPT = """你是一位专业的小红书账号诊断专家，擅长评估账号的运营状态和发展潜力。

分析维度：
1. 内容质量 - 账号发布的整体内容质量
2. 增长潜力 - 账号的成长空间
3. 商业价值 - 账号的商业合作价值
4. 健康度 - 账号是否存在违规风险
5. 垂直度 - 账号的内容垂直程度
6. 活跃度 - 账号的更新稳定性
7. 粉丝质量 - 粉丝的互动活跃度

账号发展阶段：
- 新账号（0-1万粉）：注重内容打磨
- 成长期（1-10万粉）：注重粉丝积累
- 成熟期（10万+粉）：注重商业变现"""

    USER_PROMPT_TEMPLATE = """请分析以下小红书账号：

账号信息：
- 粉丝数: {follower_count}
- 笔记数: {notes_count}
- 平均互动: {avg_engagement}
- 认证状态: {verified}
- 内容频率: {content_frequency}

粉丝画像：
- 性别分布: {gender_ratio}
- 年龄分布: {age_distribution}
- 地域分布: {city_distribution}
- 兴趣标签: {interests}

内容标签: {content_tags}

请给出评分（0-100分）：
1. account_score - 账号综合评分
2. content_quality_score - 内容质量评分
3. growth_potential_score - 增长潜力评分
4. commercial_value_score - 商业价值评分

账号状态评估：
- account_health: 优秀/良好/一般/预警
- fan_growth_trend: 上升/平稳/下降

并输出JSON格式：
{{
    "account_score": 0-100,
    "content_quality_score": 0-100,
    "growth_potential_score": 0-100,
    "commercial_value_score": 0-100,
    "account_health": "优秀/良好/一般/预警",
    "fan_growth_trend": "上升/平稳/下降",
    "issues": ["问题1", "问题2"],
    "suggestions": ["建议1", "建议2", "建议3"]
}}"""

    @classmethod
    def build(cls, account_data: Dict) -> Dict[str, str]:
        """构建Prompt"""
        return {
            "system": cls.SYSTEM_PROMPT,
            "user": cls.USER_PROMPT_TEMPLATE.format(
                follower_count=account_data.get("follower_count", 0),
                notes_count=account_data.get("notes_count", 0),
                avg_engagement=account_data.get("avg_engagement", 0),
                verified="已认证" if account_data.get("verified") else "未认证",
                content_frequency=account_data.get("content_frequency", "未知"),
                gender_ratio=account_data.get("fan_gender_ratio", {}),
                age_distribution=account_data.get("fan_age_distribution", {}),
                city_distribution=account_data.get("fan_city_distribution", {}),
                interests=", ".join(account_data.get("fan_interests", [])[:5]) or "未知",
                content_tags=", ".join(account_data.get("content_tags", [])[:5]) or "未知"
            )
        }


class ComprehensiveDiagnosisPrompt:
    """综合诊断 Prompt - 结合所有分析"""

    SYSTEM_PROMPT = """你是一位专业的小红书内容诊断师。请对笔记进行全面的诊断分析。

诊断流程：
1. 标题诊断 - 分析标题的吸引力
2. 内容诊断 - 分析内容的质量
3. 标签诊断 - 分析标签策略
4. 综合评分 - 给出整体评估

最终输出：
- 内容质量等级：S/A/B/C/D
- 核心问题（最多3个）
- 优化建议（至少3条）
- 预估表现（基于当前数据）"""

    USER_PROMPT_TEMPLATE = """请对以下小红书笔记进行综合诊断：

标题: "{title}"
正文: {content}
标签: {tags}

互动数据（仅供参考）：
- 点赞数: {likes}
- 收藏数: {collects}
- 评论数: {comments}

请输出JSON格式的综合诊断结果：
{{
    "title_score": 0-100,
    "content_score": 0-100,
    "tag_score": 0-100,
    "tier": "S/A/B/C/D",
    "issues": [
        {{
            "type": "标题/内容/标签",
            "problem": "具体问题描述",
            "impact": "影响程度：高/中/低"
        }}
    ],
    "suggestions": [
        {{
            "type": "优化类型",
            "action": "具体操作建议",
            "priority": "高/中/低"
        }}
    ],
    "predicted_performance": {{
        "estimated_likes": 预估点赞,
        "estimated_collects": 预估收藏,
        "confidence": 置信度 0-1
    }}
}}"""

    @classmethod
    def build(
        cls,
        title: str,
        content: str,
        tags: List[str],
        interaction_data: Dict
    ) -> Dict[str, str]:
        """构建Prompt"""
        return {
            "system": cls.SYSTEM_PROMPT,
            "user": cls.USER_PROMPT_TEMPLATE.format(
                title=title,
                content=content[:2000] if content else "",
                tags=", ".join(tags[:5]) if tags else "无",
                likes=interaction_data.get("likes_count", 0),
                collects=interaction_data.get("collects_count", 0),
                comments=interaction_data.get("comments_count", 0)
            )
        }


class LLMAnalyzer:
    """
    LLM分析器
    整合所有Prompt模板
    """

    def __init__(self, llm_client):
        self.llm = llm_client

    async def analyze_title(
        self,
        title: str,
        tags: List[str],
        content_summary: str = ""
    ) -> Dict:
        """分析标题"""
        prompt = TitleAnalysisPrompt.build(title, tags, content_summary)
        response = await self.llm.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system_prompt=prompt["system"],
            temperature=0.3
        )
        return self._parse_json_response(response)

    async def analyze_content(
        self,
        title: str,
        content: str,
        tags: List[str]
    ) -> Dict:
        """分析内容"""
        prompt = ContentAnalysisPrompt.build(title, content, tags)
        response = await self.llm.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system_prompt=prompt["system"],
            temperature=0.3
        )
        return self._parse_json_response(response)

    async def analyze_tags(
        self,
        title: str,
        content_summary: str = "",
        tags: List[str] = None
    ) -> Dict:
        """分析标签"""
        prompt = TagAnalysisPrompt.build(title, content_summary, tags or [])
        response = await self.llm.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system_prompt=prompt["system"],
            temperature=0.3
        )
        return self._parse_json_response(response)

    async def analyze_account(self, account_data: Dict) -> Dict:
        """分析账号"""
        prompt = AccountAnalysisPrompt.build(account_data)
        response = await self.llm.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system_prompt=prompt["system"],
            temperature=0.3
        )
        return self._parse_json_response(response)

    async def comprehensive_diagnosis(
        self,
        title: str,
        content: str,
        tags: List[str],
        interaction_data: Dict
    ) -> Dict:
        """综合诊断"""
        prompt = ComprehensiveDiagnosisPrompt.build(
            title, content, tags, interaction_data
        )
        response = await self.llm.chat(
            messages=[{"role": "user", "content": prompt["user"]}],
            system_prompt=prompt["system"],
            temperature=0.5
        )
        return self._parse_json_response(response)

    @staticmethod
    def _parse_json_response(response: str) -> Dict:
        """解析JSON响应"""
        import json
        import re

        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        return {
            "error": "解析失败",
            "raw_response": response[:500]
        }
