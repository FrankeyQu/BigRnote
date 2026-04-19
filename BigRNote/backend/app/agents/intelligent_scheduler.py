"""
智能 Agent 调度器
基于技术升级方案实现的多Agent协作系统
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger("bigrnote.scheduler")


class AgentCapability(Enum):
    """Agent能力枚举"""
    TITLE_ANALYSIS = "title_analysis"
    CONTENT_ANALYSIS = "content_analysis"
    VISUAL_ANALYSIS = "visual_analysis"
    TREND_ANALYSIS = "trend_analysis"
    AUDIENCE_ANALYSIS = "audience_analysis"
    SEO_OPTIMIZATION = "seo_optimization"
    EMOTIONAL_ANALYSIS = "emotional_analysis"
    STRUCTURE_ANALYSIS = "structure_analysis"


@dataclass
class AgentSpec:
    """Agent规格定义"""
    name: str
    capabilities: Set[AgentCapability]
    priority: int  # 优先级 1-10
    timeout_seconds: int
    cost_weight: float  # 资源消耗权重
    accuracy_weight: float  # 准确性权重


# Agent能力矩阵
AGENT_SPECS = {
    'content_expert': AgentSpec(
        name='content_expert',
        capabilities={
            AgentCapability.CONTENT_ANALYSIS,
            AgentCapability.STRUCTURE_ANALYSIS,
            AgentCapability.EMOTIONAL_ANALYSIS
        },
        priority=9,
        timeout_seconds=15,
        cost_weight=1.0,
        accuracy_weight=0.95
    ),
    'visual_expert': AgentSpec(
        name='visual_expert',
        capabilities={
            AgentCapability.VISUAL_ANALYSIS,
            AgentCapability.TREND_ANALYSIS
        },
        priority=8,
        timeout_seconds=12,
        cost_weight=0.8,
        accuracy_weight=0.90
    ),
    'growth_expert': AgentSpec(
        name='growth_expert',
        capabilities={
            AgentCapability.TREND_ANALYSIS,
            AgentCapability.SEO_OPTIMIZATION,
            AgentCapability.AUDIENCE_ANALYSIS
        },
        priority=7,
        timeout_seconds=10,
        cost_weight=0.6,
        accuracy_weight=0.88
    ),
    'audience_expert': AgentSpec(
        name='audience_expert',
        capabilities={
            AgentCapability.AUDIENCE_ANALYSIS,
            AgentCapability.EMOTIONAL_ANALYSIS
        },
        priority=6,
        timeout_seconds=12,
        cost_weight=0.7,
        accuracy_weight=0.92
    )
}


@dataclass
class DiagnosisRequest:
    """诊断请求"""
    note_id: str
    title: str
    content: str
    images: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    category: str = "lifestyle"
    priority: int = 5  # 1-10
    context: Optional[Dict] = None


@dataclass
class DiagnosisResult:
    """诊断结果"""
    request_id: str
    agent_results: Dict[str, Any]
    final_score: float
    model_a_score: float  # LightGBM预评分
    processing_time_ms: int
    confidence: float
    recommendations: List[str]
    radar_data: Dict[str, float]


@dataclass
class AgentTask:
    """Agent任务"""
    agent_name: str
    capability: AgentCapability
    request: DiagnosisRequest
    future: Optional[asyncio.Future] = None


class IntelligentScheduler:
    """
    智能Agent调度器
    
    核心功能：
    1. 根据预评分智能选择Agent组合
    2. 并行执行Agent任务
    3. 结果聚合与评分融合
    """
    
    def __init__(self):
        self.agents: Dict[str, Any] = {}
        self.model_ensemble = None
        self.max_concurrent = 4
        self.semaphore = asyncio.Semaphore(self.max_concurrent)
        self._agent_registry: Dict[str, AgentSpec] = AGENT_SPECS
    
    def register_agent(self, name: str, agent_instance: Any):
        """注册Agent实例"""
        self.agents[name] = agent_instance
        logger.info(f"Agent注册成功: {name}")
    
    def set_model_ensemble(self, ensemble):
        """设置模型集成器"""
        self.model_ensemble = ensemble
    
    async def diagnose(self, request: DiagnosisRequest) -> DiagnosisResult:
        """
        智能诊断入口
        """
        start_time = time.time()
        
        # 1. 快速预评分 (Model A - LightGBM)
        model_a_score = await self._get_model_a_score(request)
        logger.info(f"Model A 预评分: {model_a_score}")
        
        # 2. 根据预判决定Agent组合
        selected_agents = self._select_agents(request, model_a_score)
        logger.info(f"选定的Agent: {selected_agents}")
        
        # 3. 并行执行选定的Agent
        agent_tasks = [
            self._run_agent(agent_name, request)
            for agent_name in selected_agents
        ]
        
        agent_results = await asyncio.gather(*agent_tasks, return_exceptions=True)
        
        # 4. 处理异常结果
        valid_results = [
            r for r in agent_results 
            if not isinstance(r, Exception)
        ]
        
        # 5. 结果聚合
        aggregated = self._aggregate_results(valid_results, model_a_score)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        return DiagnosisResult(
            request_id=request.note_id,
            agent_results=aggregated['agent_outputs'],
            final_score=aggregated['final_score'],
            model_a_score=model_a_score,
            processing_time_ms=processing_time,
            confidence=aggregated['confidence'],
            recommendations=aggregated['recommendations'],
            radar_data=aggregated['radar_data']
        )
    
    async def _get_model_a_score(self, request: DiagnosisRequest) -> float:
        """获取Model A预判分数"""
        if not self.model_ensemble:
            return 50.0
        
        try:
            # 提取特征
            from app.ml.feature_extractor import FeatureExtractor, NoteFeatures
            
            extractor = FeatureExtractor()
            features = extractor.extract({
                'title': request.title,
                'content': request.content,
                'images': request.images,
                'tags': request.tags,
                'category': request.category
            })
            
            # 模型预测
            result = self.model_ensemble.predict(features, request.category)
            return result.get('score', 50.0)
        
        except Exception as e:
            logger.error(f"Model A 预测失败: {e}")
            return 50.0
    
    def _select_agents(self, request: DiagnosisRequest, pre_score: float) -> List[str]:
        """
        根据请求特征和预判分数智能选择Agent
        """
        base_agents = ['content_expert']  # 基础Agent（必须）
        
        # 根据预判分数调整
        if pre_score < 40:
            # 低分笔记需要更详细的分析
            base_agents.extend(['visual_expert', 'growth_expert', 'audience_expert'])
        elif pre_score < 70:
            # 中等分数
            base_agents.extend(['visual_expert', 'growth_expert'])
        else:
            # 高分笔记，快速验证
            base_agents.append('visual_expert')
        
        # 根据内容类型调整
        if len(request.images) > 3:
            base_agents.append('visual_expert')
        
        if any(keyword in request.title for keyword in ['测评', '推荐', '教程']):
            base_agents.append('growth_expert')
        
        return list(set(base_agents))
    
    async def _run_agent(self, agent_name: str, request: DiagnosisRequest) -> Dict:
        """执行单个Agent"""
        async with self.semaphore:
            agent = self.agents.get(agent_name)
            if not agent:
                return {'error': f'Agent {agent_name} not found'}
            
            spec = self._agent_registry.get(agent_name)
            timeout = spec.timeout_seconds if spec else 15
            
            try:
                result = await asyncio.wait_for(
                    agent.analyze(request),
                    timeout=timeout
                )
                result['agent_name'] = agent_name
                return result
            
            except asyncio.TimeoutError:
                logger.warning(f"{agent_name} 执行超时")
                return {'error': f'{agent_name} timeout', 'agent_name': agent_name}
            
            except Exception as e:
                logger.error(f"{agent_name} 执行失败: {e}")
                return {'error': str(e), 'agent_name': agent_name}
    
    def _aggregate_results(
        self,
        agent_results: List[Dict],
        pre_score: float
    ) -> Dict:
        """
        多Agent结果聚合
        """
        if not agent_results:
            return {
                'agent_outputs': {},
                'final_score': pre_score,
                'confidence': 0.5,
                'recommendations': ['分析过程中出现异常，建议重新提交'],
                'radar_data': self._build_default_radar(pre_score)
            }
        
        # Agent权重
        weights = {
            'content_expert': 0.35,
            'visual_expert': 0.25,
            'growth_expert': 0.25,
            'audience_expert': 0.15
        }
        
        weighted_sum = 0.0
        total_weight = 0.0
        recommendations = []
        agent_outputs = {}
        radar_data = {
            'title': 0.0,
            'content': 0.0,
            'visual': 0.0,
            'growth': 0.0,
            'audience': 0.0
        }
        
        for result in agent_results:
            if 'error' in result:
                continue
            
            agent_name = result.get('agent_name', 'unknown')
            agent_score = result.get('score', pre_score)
            weight = weights.get(agent_name, 0.2)
            
            weighted_sum += agent_score * weight
            total_weight += weight
            
            # 收集建议
            if 'recommendations' in result:
                recommendations.extend(result['recommendations'])
            
            # 收集雷达图数据
            if 'radar' in result:
                for key in radar_data:
                    if key in result['radar']:
                        radar_data[key] = max(radar_data[key], result['radar'][key])
            
            agent_outputs[agent_name] = result
        
        # 计算最终分数
        if total_weight > 0:
            llm_based_score = weighted_sum / total_weight
        else:
            llm_based_score = pre_score
        
        # Model A 与 LLM 结果融合
        # Model A 占 30%，Agent分析占 70%
        final_score = 0.3 * pre_score + 0.7 * llm_based_score
        
        # 去重并限制建议数量
        recommendations = list(dict.fromkeys(recommendations))[:5]
        
        # 计算置信度
        confidence = min(0.95, 0.5 + (len(agent_results) / 4) * 0.45)
        
        # 确保雷达图数据有效
        if all(v == 0.0 for v in radar_data.values()):
            radar_data = self._build_default_radar(final_score)
        
        return {
            'agent_outputs': agent_outputs,
            'final_score': round(final_score, 1),
            'confidence': round(confidence, 2),
            'recommendations': recommendations,
            'radar_data': radar_data
        }
    
    def _build_default_radar(self, score: float) -> Dict[str, float]:
        """构建默认雷达图数据"""
        return {
            'title': score,
            'content': score,
            'visual': score,
            'growth': score,
            'audience': score
        }
    
    def get_capabilities(self) -> Dict[str, Set[AgentCapability]]:
        """获取所有Agent能力"""
        return {
            name: spec.capabilities 
            for name, spec in self._agent_registry.items()
        }


# 全局调度器实例
scheduler = IntelligentScheduler()
