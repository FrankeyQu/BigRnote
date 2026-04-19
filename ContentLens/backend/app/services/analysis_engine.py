import json
import time
from typing import Optional
from app.services.llm import get_llm
from app.services.data_collector import get_collector


class AnalysisEngine:
    """
    内容分析引擎
    核心业务逻辑层
    """
    
    def __init__(self):
        self.llm = get_llm()
        self.collector = get_collector()
    
    async def analyze_title(
        self,
        title: str,
        category: Optional[str] = None,
    ) -> dict:
        """
        标题分析
        """
        system_prompt = """你是一个专业的内容营销专家，擅长分析社交媒体内容的标题。

请分析给定的标题，从以下维度进行评估：
1. 吸引力评分 (0-100): 标题能否吸引用户点击
2. 关键词提取: 提取标题中的核心关键词
3. SEO评分 (0-100): 搜索引擎优化友好程度
4. 钩子评分 (0-100): 是否使用了有效的钩子技巧
5. 情感词汇: 标题中使用的情感词汇

请用JSON格式返回结果。"""
        
        user_prompt = f"标题: {title}\n类别: {category or '未指定'}"
        
        content, usage = await self.llm.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
            temperature=0.3,
        )
        
        try:
            result = json.loads(content)
            return {
                "score": result.get("attractiveness", 70),
                "attractiveness": result.get("attractiveness", 70),
                "keywords": result.get("keywords", []),
                "seo_score": result.get("seo_score", 70),
                "suggestions": result.get("suggestions", []),
                "hook_score": result.get("hook_score", 70),
                "emotion_words": result.get("emotion_words", []),
                "tokens_used": usage["total_tokens"],
            }
        except json.JSONDecodeError:
            return {
                "score": 70,
                "attractiveness": 70,
                "keywords": [],
                "seo_score": 70,
                "suggestions": ["标题结构良好"],
                "hook_score": 70,
                "emotion_words": [],
                "tokens_used": usage["total_tokens"],
            }
    
    async def analyze_content(
        self,
        title: str,
        content: str,
        category: Optional[str] = None,
    ) -> dict:
        """
        内容分析
        """
        system_prompt = """你是一个专业的内容质量评估专家。

请分析内容的质量，从以下维度评估：
1. 可读性评分 (0-100): 内容是否易于阅读理解
2. 结构评分 (0-100): 内容结构是否清晰
3. 信息密度 (0-100): 单位字数内传递的信息量
4. 情感共鸣 (0-100): 内容能否引发读者情感共鸣
5. 改进建议: 具体可操作的改进建议

请用JSON格式返回结果。"""
        
        user_prompt = f"标题: {title}\n内容: {content}\n类别: {category or '未指定'}"
        
        content_text, usage = await self.llm.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
            temperature=0.3,
        )
        
        try:
            result = json.loads(content_text)
            return {
                "score": result.get("overall_score", 70),
                "readability": result.get("readability", 70),
                "structure": result.get("structure", 70),
                "information_density": result.get("information_density", 70),
                "emotional_resonance": result.get("emotional_resonance", 70),
                "suggestions": result.get("suggestions", []),
                "tokens_used": usage["total_tokens"],
            }
        except json.JSONDecodeError:
            return {
                "score": 70,
                "readability": 70,
                "structure": 70,
                "information_density": 70,
                "emotional_resonance": 70,
                "suggestions": ["内容质量良好"],
                "tokens_used": usage["total_tokens"],
            }
    
    async def analyze_tags(
        self,
        tags: list[str],
        category: Optional[str] = None,
        platform: str = "xhs",
    ) -> dict:
        """
        标签分析
        """
        system_prompt = """你是一个专业的社交媒体营销专家，精通各平台标签策略。

请分析标签的有效性：
1. 标签热度: 各标签的热门程度
2. 竞争程度: 标签下的竞争激烈程度
3. 推荐标签: 更适合的替代或补充标签
4. 策略建议: 标签使用策略建议

请用JSON格式返回结果。"""
        
        user_prompt = f"标签: {', '.join(tags)}\n类别: {category or '未指定'}\n平台: {platform}"
        
        content, usage = await self.llm.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
            temperature=0.3,
        )
        
        try:
            result = json.loads(content)
            return {
                "score": result.get("score", 70),
                "hot_tags": result.get("hot_tags", []),
                "competition_level": result.get("competition_level", "medium"),
                "recommended_tags": result.get("recommended_tags", []),
                "suggestions": result.get("suggestions", []),
                "tokens_used": usage["total_tokens"],
            }
        except json.JSONDecodeError:
            return {
                "score": 70,
                "hot_tags": [],
                "competition_level": "medium",
                "recommended_tags": [],
                "suggestions": ["标签策略良好"],
                "tokens_used": usage["total_tokens"],
            }
    
    async def predict_engagement(
        self,
        title: str,
        content: str,
        category: Optional[str] = None,
        platform: str = "xhs",
    ) -> dict:
        """
        互动预测
        """
        system_prompt = """你是一个专业的数据分析师，擅长预测社交媒体内容的互动表现。

基于给定的内容，预测其互动表现：
1. 预估点赞数
2. 预估收藏数
3. 预估评论数
4. 预估分享数
5. 预测置信度 (0-1)

预测应该考虑：平台特性、内容质量、发布时机、账号权重等因素。

请用JSON格式返回结果。"""
        
        user_prompt = f"标题: {title}\n内容: {content[:500]}...\n类别: {category or '未指定'}\n平台: {platform}"
        
        content_text, usage = await self.llm.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
            temperature=0.3,
        )
        
        try:
            result = json.loads(content_text)
            return {
                "predicted_likes": result.get("predicted_likes", 100),
                "predicted_collects": result.get("predicted_collects", 50),
                "predicted_comments": result.get("predicted_comments", 20),
                "predicted_shares": result.get("predicted_shares", 10),
                "confidence": result.get("confidence", 0.7),
                "confidence_level": result.get("confidence_level", "medium"),
                "tokens_used": usage["total_tokens"],
            }
        except json.JSONDecodeError:
            return {
                "predicted_likes": 100,
                "predicted_collects": 50,
                "predicted_comments": 20,
                "predicted_shares": 10,
                "confidence": 0.7,
                "confidence_level": "medium",
                "tokens_used": usage["total_tokens"],
            }
    
    async def analyze_account(
        self,
        platform: str,
        account_id: str,
    ) -> dict:
        """
        账号诊断
        """
        account_info = await self.collector.get_account_info(platform, account_id)
        notes = await self.collector.get_account_notes(platform, account_id, limit=20)
        
        system_prompt = """你是一个专业的账号诊断专家。

基于账号信息和近期内容，进行全面诊断：
1. 账号评分 (0-100)
2. 内容质量评分
3. 增长潜力评估
4. 粉丝分析
5. 内容模式分析
6. 发布策略分析
7. 改进建议

请用JSON格式返回结果。"""
        
        user_prompt = f"""账号信息: {json.dumps(account_info, ensure_ascii=False)}
近期笔记: {json.dumps(notes[:10], ensure_ascii=False)}"""
        
        content, usage = await self.llm.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
            temperature=0.3,
        )
        
        try:
            result = json.loads(content)
            return {
                "account_score": result.get("account_score", 70),
                "content_quality_score": result.get("content_quality_score", 70),
                "growth_potential_score": result.get("growth_potential_score", 70),
                "fan_analysis": result.get("fan_analysis", {}),
                "content_pattern": result.get("content_pattern", {}),
                "content_analysis": result.get("content_analysis", {}),
                "posting_strategy": result.get("posting_strategy", {}),
                "recommendations": result.get("recommendations", []),
                "action_plan": result.get("action_plan", []),
                "tokens_used": usage["total_tokens"],
            }
        except json.JSONDecodeError:
            return {
                "account_score": 70,
                "content_quality_score": 70,
                "growth_potential_score": 70,
                "fan_analysis": {},
                "content_pattern": {},
                "content_analysis": {},
                "posting_strategy": {},
                "recommendations": [],
                "action_plan": [],
                "tokens_used": usage["total_tokens"],
            }
    
    async def analyze_trends(
        self,
        platform: str,
        category: Optional[str] = None,
        time_range: str = "30d",
    ) -> dict:
        """
        趋势分析
        """
        trending = await self.collector.get_trending_topics(platform, category, time_range)
        
        system_prompt = """你是一个专业的趋势分析师。

分析热门话题和新兴趋势：
1. 热门话题排行
2. 增长最快的新兴趋势
3. 最佳发布时机
4. 内容创作建议

请用JSON格式返回结果。"""
        
        user_prompt = f"热门话题: {json.dumps(trending[:20], ensure_ascii=False)}\n时间范围: {time_range}"
        
        content, usage = await self.llm.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
            temperature=0.3,
        )
        
        try:
            result = json.loads(content)
            return {
                "hot_topics": result.get("hot_topics", []),
                "emerging_trends": result.get("emerging_trends", []),
                "best_posting_times": result.get("best_posting_times", []),
                "tokens_used": usage["total_tokens"],
            }
        except json.JSONDecodeError:
            return {
                "hot_topics": [],
                "emerging_trends": [],
                "best_posting_times": [],
                "tokens_used": usage["total_tokens"],
            }
    
    async def generate_optimization(
        self,
        title: str,
        content: str,
        optimization_type: str = "both",
        num_variants: int = 3,
    ) -> dict:
        """
        生成优化方案
        """
        system_prompt = f"""你是一个专业的内容优化专家。

基于原始内容，生成{num_variants}个优化版本，并解释每个版本的改进点。

对于每个变体，请说明：
1. 优化后的内容
2. 预估改进幅度
3. 适用场景

请用JSON格式返回结果，包含一个'veariants'数组。"""
        
        user_prompt = f"原始标题: {title}\n原始内容: {content[:500]}\n优化类型: {optimization_type}"
        
        content_text, usage = await self.llm.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
            temperature=0.7,
        )
        
        try:
            result = json.loads(content_text)
            return {
                "variants": result.get("variants", []),
                "best_option": result.get("best_option", ""),
                "tokens_used": usage["total_tokens"],
            }
        except json.JSONDecodeError:
            return {
                "variants": [],
                "best_option": title,
                "tokens_used": usage["total_tokens"],
            }


engine = AnalysisEngine()


def get_engine() -> AnalysisEngine:
    return engine
