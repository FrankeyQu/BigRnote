"""
Prompt组件系统
基于技术升级方案实现的可组合Prompt系统
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any
from string import Template


class PromptComponent:
    """Prompt组件基类"""
    
    def __init__(self, name: str):
        self.name = name
        self.system_prompt = ""
        self.user_template = Template("")
    
    def render(self, **kwargs) -> Dict[str, str]:
        """渲染Prompt"""
        return {
            'system': self.system_prompt,
            'user': self.user_template.substitute(**kwargs)
        }


class TitleAnalysisComponent(PromptComponent):
    """标题分析组件"""
    
    def __init__(self):
        super().__init__("title_analysis")
        
        self.system_prompt = """你是一位专注于社交媒体内容优化的资深编辑。

你的任务是分析并评估小红书笔记标题的质量。

分析维度：
1. 吸引力 - 标题是否能引起用户好奇心
2. 清晰度 - 标题是否清晰传达内容价值
3. 关键词 - 是否包含有效的搜索关键词
4. 情感共鸣 - 是否触发情感反应
5. 格式规范 - 是否符合平台最佳实践

输出格式要求：
- 得分范围: 0-100
- 必须包含具体问题指出
- 必须包含可操作的优化建议
- 避免模糊的通用建议

你的分析必须基于客观标准，不要给予过高的分数。"""
        
        self.user_template = Template("""请分析以下小红书笔记标题：

标题: "${title}"
类别: "${category}"
标签: ${tags}

请从以下维度进行评分并给出分析：
1. 标题吸引力 (0-100分)
2. 标题清晰度 (0-100分)  
3. SEO友好度 (0-100分)
4. 情感共鸣度 (0-100分)

并给出：
- 当前标题存在的问题（最多3点）
- 优化建议（至少2条具体建议）
- 改进后的标题示例（1-2个）

请用JSON格式返回结果。""")


class ContentStructureComponent(PromptComponent):
    """内容结构分析组件"""
    
    def __init__(self):
        super().__init__("content_structure")
        
        self.system_prompt = """你是一位内容结构专家，擅长分析小红书笔记的段落组织、信息架构和阅读体验。

分析维度：
1. 开篇吸引力 - 开头是否能抓住读者
2. 信息层次 - 内容是否有清晰的信息层次
3. 段落长度 - 段落是否适合移动端阅读
4. 视觉节奏 - 是否有多样化的内容形式（列表、引用等）
5. 行动号召 - 结尾是否有清晰的CTA

优秀的小红书内容特征：
- 开头3行内出现"钩子"
- 使用emoji和分段增加可读性
- 适当使用数字和列表
- 结尾有互动引导"""
        
        self.user_template = Template("""分析以下笔记的内容结构：

标题: "${title}"
正文: "${content}"

请评估：
1. 开篇钩子效果 (0-100分)
2. 信息层次清晰度 (0-100分)
3. 段落长度合理性 (0-100分)
4. 内容可读性 (0-100分)
5. 结尾CTA效果 (0-100分)

识别：
- 结构性问题（最多3点）
- 优秀设计（可选，1-2点）
- 改进建议（至少3条）

请用JSON格式返回结果。""")


class VisualAnalysisComponent(PromptComponent):
    """视觉元素分析组件"""
    
    def __init__(self):
        super().__init__("visual_analysis")
        
        self.system_prompt = """你是一位小红书视觉设计专家，精通图片美学、封面设计和视觉营销。

分析维度：
1. 封面吸引力 - 封面图是否能抓住注意力
2. 色彩搭配 - 配色是否和谐且符合内容调性
3. 信息传达 - 图片是否清晰传达内容主题
4. 品牌一致性 - 整体视觉风格是否统一
5. 平台适配 - 是否适合小红书平台的展示

小红书视觉最佳实践：
- 封面图使用高对比度
- 文字叠加要精简有力
- 保持统一的滤镜风格
- 图片数量与内容长度匹配"""
        
        self.user_template = Template("""分析以下笔记的视觉元素：

笔记信息：
- 标题: "${title}"
- 图片数量: ${image_count}
- 标签: ${tags}
- 内容类型: ${content_type}

请从以下角度给出评估：
1. 封面设计吸引力 (0-100分)
2. 视觉一致性 (0-100分)
3. 图片数量合理性 (0-100分)
4. 标签视觉协调性 (0-100分)

给出：
- 视觉问题分析（最多3点）
- 优化建议（至少2条具体建议）

请用JSON格式返回结果。""")


class ChainOfThoughtComponent(PromptComponent):
    """Chain-of-Thought推理组件"""
    
    def __init__(self):
        super().__init__("cot_diagnosis")
        
        self.system_prompt = """你是一位专业的小红书内容诊断师。请按照以下推理链分析笔记。

## 推理步骤

### 第一步：初步评估
- 阅读标题，判断用户预期
- 浏览正文，了解内容类型
- 查看标签，推断目标受众

### 第二步：维度分析
依次分析以下维度（每个维度给出0-100分和简短说明）：
1. 标题质量
2. 内容价值
3. 视觉呈现
4. SEO优化
5. 互动潜力

### 第三步：问题识别
基于以上分析，识别核心问题：
- 最重要的问题是什么？（1个）
- 次要问题有哪些？（1-2个）

### 第四步：优先级排序
将问题按"影响程度"和"修复难度"排序。

### 第五步：综合评分
结合各维度得分，给出最终综合评分（0-100分）。

输出格式要求：严格按照JSON格式输出。"""
        
        self.user_template = Template("""## 待分析笔记

类别：${category}
标题：${title}
正文：${content}
标签：${tags}

## 输出格式

```json
{
    "step1_initial": {
        "title_impression": "...",
        "content_type": "...",
        "target_audience": "..."
    },
    "step2_dimensions": {
        "title_quality": {"score": 0-100, "reason": "..."},
        "content_value": {"score": 0-100, "reason": "..."},
        "visual_presentation": {"score": 0-100, "reason": "..."},
        "seo_optimization": {"score": 0-100, "reason": "..."},
        "engagement_potential": {"score": 0-100, "reason": "..."}
    },
    "step3_problems": {
        "primary": {"issue": "...", "impact": "..."},
        "secondary": [{"issue": "...", "impact": "..."}]
    },
    "step4_priority": ["优先解决1", "优先解决2"],
    "step5_final_score": {
        "score": 0-100,
        "confidence": 0.0-1.0,
        "summary": "..."
    },
    "recommendations": ["建议1", "建议2", "建议3"]
}
```""")


class PromptBuilder:
    """
    Prompt构建器 - 组合多个组件生成完整Prompt
    """
    
    def __init__(self):
        self.components: Dict[str, PromptComponent] = {
            'title': TitleAnalysisComponent(),
            'content': ContentStructureComponent(),
            'visual': VisualAnalysisComponent(),
            'cot': ChainOfThoughtComponent()
        }
    
    def build(self, task_type: str, context: Dict[str, Any]) -> Dict[str, str]:
        """构建完整Prompt"""
        component = self.components.get(task_type)
        if not component:
            raise ValueError(f"Unknown task type: {task_type}")
        
        return component.render(**context)
    
    def build_multi_agent(self, tasks: List[str], context: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
        """为多Agent场景生成Prompt组合"""
        return {
            task: self.build(task, context)
            for task in tasks
        }
    
    def build_diagnosis(self, title: str, content: str, category: str, tags: List[str]) -> Dict[str, str]:
        """构建诊断Prompt"""
        return self.build('cot', {
            'title': title,
            'content': content[:2000] if content else '',  # 限制长度
            'category': category,
            'tags': ', '.join(tags[:10]) if tags else '未设置'
        })


# 全局Prompt构建器
prompt_builder = PromptBuilder()
