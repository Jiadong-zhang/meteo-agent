from __future__ import annotations

import re
from dataclasses import asdict, dataclass


@dataclass
class AgentTask:
    order: int
    agent: str
    task: str
    inputs: list[str]
    outputs: list[str]
    route_to: list[str]
    reason: str


REGION_PATTERNS = [
    r"(华北|华南|华东|东北|西北|西南|青藏高原|长江流域|黄河流域|珠三角|京津冀|中国|全球|广西|四川|新疆|内蒙古|北京|天津|河北|河南|山东|山西)",
    r"([A-Za-z][A-Za-z\s-]{2,40})(?:区域|region|basin)",
]

TIME_PATTERNS = [
    r"(\d{4}\s*[-到至]\s*\d{4})",
    r"(\d{4}年\s*\d{1,2}月?\s*[-到至]\s*\d{4}年?\s*\d{1,2}月?)",
    r"(未来\d{1,3}[天小时月年])",
    r"(逐小时|逐日|逐月|年际|季节|短时|短期|长期|日尺度|月尺度|小时尺度)",
]

DATA_KEYWORDS = [
    "数据",
    "数据集",
    "资料",
    "下载",
    "ERA5",
    "GFS",
    "CMIP",
    "NCEP",
    "站点",
    "格点",
    "栅格",
    "雷达",
    "卫星",
    "再分析",
]
LITERATURE_KEYWORDS = ["文献", "论文", "调研", "综述", "研究", "方法依据", "参考"]
CODE_KEYWORDS = ["代码", "python", "Python", "脚本", "运行", "计算", "画图", "绘图", "图表", "可视化", "生成代码", "出图"]
PROCESSING_KEYWORDS = [
    "处理",
    "同化",
    "订正",
    "插值",
    "站点转栅格",
    "站点转格点",
    "融合",
    "降尺度",
    "Gamma",
    "gamma",
    "极值",
    "极端",
    "质控",
    "评估",
    "对比",
    "偏态",
    "长尾",
    "均值",
    "极大值",
    "极小值",
]


def _contains_any(query: str, keywords: list[str]) -> bool:
    lowered = query.lower()
    return any(keyword.lower() in lowered for keyword in keywords)


def infer_task_type(query: str) -> str:
    lowered = query.lower()
    if _contains_any(query, ["同化", "站点转栅格", "站点转格点", "插值", "融合", "nudging", "assimilation"]):
        return "assimilation"
    if _contains_any(query, ["多模式", "多模型", "CMIP", "情景", "集合", "ensemble", "模式选择"]):
        return "model_selection"
    if _contains_any(query, ["降尺度", "downscaling"]):
        return "downscaling"
    if _contains_any(query, ["极值", "极端", "SPI", "SPEI", "Gamma", "gamma", "长尾", "偏态"]):
        return "extreme_distribution"
    if "订正" in query or "bias correction" in lowered:
        return "bias_correction"
    return "general"


def infer_variables(query: str) -> list[str]:
    variables: list[str] = []
    if _contains_any(query, ["降水", "precip", "rain", "SPI", "SPEI", "暴雨"]):
        variables.append("precipitation")
    if _contains_any(query, ["气温", "温度", "temperature", "高温", "低温"]):
        variables.append("temperature")
    if _contains_any(query, ["风", "wind", "风速", "风向"]):
        variables.append("wind")
    if _contains_any(query, ["湿度", "humidity"]):
        variables.append("humidity")
    if _contains_any(query, ["辐射", "radiation"]):
        variables.append("radiation")
    return variables


def extract_first(patterns: list[str], query: str) -> list[str]:
    values: list[str] = []
    for pattern in patterns:
        for match in re.finditer(pattern, query, flags=re.IGNORECASE):
            value = next((group for group in match.groups() if group), match.group(0))
            value = re.sub(r"\s+", " ", value).strip()
            if value and value not in values:
                values.append(value)
    return values


def infer_requirements(query: str, task_type: str, variables: list[str]) -> dict:
    intents: list[str] = []
    if _contains_any(query, LITERATURE_KEYWORDS):
        intents.append("literature_review")
    if _contains_any(query, DATA_KEYWORDS):
        intents.append("dataset_discovery")
    if _contains_any(query, PROCESSING_KEYWORDS):
        intents.append("processing_plan")
    if _contains_any(query, CODE_KEYWORDS):
        intents.append("code_execution")

    pure_literature = "literature_review" in intents and not any(
        intent in intents for intent in ["dataset_discovery", "processing_plan", "code_execution"]
    )
    if pure_literature:
        intents = ["literature_review"]

    if task_type in {"assimilation", "downscaling", "extreme_distribution", "bias_correction"} and not pure_literature:
        if "literature_review" not in intents:
            intents.append("literature_review")
        if "dataset_discovery" not in intents:
            intents.append("dataset_discovery")
        if "processing_plan" not in intents:
            intents.append("processing_plan")

    if not intents:
        intents = ["literature_review", "dataset_discovery", "processing_plan"]

    regions = extract_first(REGION_PATTERNS, query)
    temporal_scales = extract_first(TIME_PATTERNS, query)
    outputs: list[str] = []
    if _contains_any(query, ["预报", "预测", "forecast"]):
        outputs.append("forecast product")
    if _contains_any(query, ["订正", "bias", "correction"]):
        outputs.append("bias-corrected field")
    if _contains_any(query, ["栅格", "格点", "gridded"]):
        outputs.append("gridded field")
    if _contains_any(query, ["图", "chart", "可视化", "绘图", "画图"]):
        outputs.append("figures/charts")
    if _contains_any(query, ["评估", "指标", "RMSE", "MAE", "相关系数"]):
        outputs.append("evaluation metrics")

    data_constraints = [keyword for keyword in DATA_KEYWORDS if keyword.lower() in query.lower()]
    methods = [keyword for keyword in PROCESSING_KEYWORDS if keyword.lower() in query.lower()]
    return {
        "task_type": task_type,
        "intents": list(dict.fromkeys(intents)),
        "variables": variables,
        "regions": regions,
        "temporal_scales": temporal_scales,
        "data_constraints": data_constraints,
        "methods": methods,
        "target_outputs": outputs,
    }


def build_agent_tasks(query: str, requirements: dict, forum_needs: list[str]) -> list[AgentTask]:
    task_type = requirements["task_type"]
    variables = requirements["variables"] or ["未指定变量"]
    intents = requirements["intents"]
    literature_only = intents == ["literature_review"]
    regions = requirements["regions"] or ["未指定区域"]
    temporal_scales = requirements["temporal_scales"] or ["未指定时段/频率"]
    target_outputs = requirements["target_outputs"] or ["研究建议与可执行流程"]

    tasks: list[AgentTask] = [
        AgentTask(
            order=1,
            agent="DecomposerAgent",
            task=(
                f"分析用户 query：任务类型={task_type}；意图={intents}；变量={variables}；"
                f"区域={regions}；时间/频率={temporal_scales}；目标输出={target_outputs}。"
            ),
            inputs=["user query", "forum_analysis"],
            outputs=["query_requirements", "agent_tasks", "routing_graph", "run_order"],
            route_to=[],
            reason="先把自然语言需求拆成可路由子任务，后续 agent 只处理自己的输入输出。",
        ),
        AgentTask(
            order=2,
            agent="ForumAnalysisAgent",
            task="读取论坛 QA benchmark 的问题画像，把常见数据获取、代码作图、同化/插值、极值统计痛点作为任务约束。",
            inputs=["forum benchmark jsonl", "query_requirements"],
            outputs=["forum_analysis", "common_user_needs"],
            route_to=[],
            reason="论坛问题用于校准系统要解决的真实气象研究生痛点。",
        ),
    ]

    next_order = 3
    if any(intent in intents for intent in ["literature_review", "dataset_discovery", "processing_plan"]):
        tasks.append(
            AgentTask(
                order=next_order,
                agent="DeepResearchAgent",
                task=(
                    f"围绕 {task_type}/{variables} 生成检索 query，检索并筛选论文；"
                    "抽取论文 input/output/data/method，并总结跨论文共性规律。"
                ),
                inputs=["query_requirements", "user query"],
                outputs=["matched_papers", "paper_io_data", "cross_paper_patterns", "dataset_hints"],
                route_to=[],
                reason="文献中的数据源、处理流程和共性做法是数据搜索与处理规划的证据来源。",
            )
        )
        next_order += 1

    if "dataset_discovery" in intents or "processing_plan" in intents or (
        task_type in {"assimilation", "downscaling", "model_selection", "bias_correction"} and not literature_only
    ):
        tasks.append(
            AgentTask(
                order=next_order,
                agent="DatasetSearchAgent",
                task=(
                    f"验证适合 {regions}、{temporal_scales}、变量={variables} 的数据源；"
                    "给出官网、下载入口、人工获取网站和不可直接下载但有价值的数据来源。"
                ),
                inputs=["query_requirements", "dataset_hints", "paper_io_data", "local dataset catalog"],
                outputs=["validated_datasets", "web_dataset_results", "non_downloadable_but_valuable_sources"],
                route_to=[],
                reason="把论文或用户提到的数据名转成可操作的数据来源或访问建议。",
            )
        )
        next_order += 1

    if "processing_plan" in intents or "code_execution" in intents:
        tasks.append(
            AgentTask(
                order=next_order,
                agent="ProcessingPlannerAgent",
                task=(
                    f"基于任务类型={task_type}、目标输出={target_outputs} 和已验证数据源，"
                    "规划数据质控、变量/单位检查、处理方法、评估指标和失败兜底策略。"
                ),
                inputs=["query_requirements", "validated_datasets", "cross_paper_patterns"],
                outputs=["processing_plan", "quality_control_plan", "evaluation_plan"],
                route_to=[],
                reason="用户真正的痛点是找到数据后不知道怎么处理。",
            )
        )
        next_order += 1

    if "code_execution" in intents:
        tasks.append(
            AgentTask(
                order=next_order,
                agent="CodeAgent",
                task=(
                    f"根据处理计划运行或生成代码 demo。当前优先覆盖 {task_type}："
                    "站点转栅格、nudging 同化、Gamma/偏态诊断、指标计算和图表输出。"
                ),
                inputs=["processing_plan", "validated_datasets or demo data"],
                outputs=["generated_code", "metrics", "figures"],
                route_to=[],
                reason=f"{task_type} 任务需要展示数据处理与评估结果。",
            )
        )
        next_order += 1

    tasks.append(
        AgentTask(
            order=next_order,
            agent="ReportAgent",
            task="汇总 trace、文献规律、数据来源、处理计划、代码结果，形成前端报告。",
            inputs=["all previous outputs"],
            outputs=["report"],
            route_to=[],
            reason="现场展示需要一个可读的结论和证据链。",
        )
    )

    for index, task in enumerate(tasks[:-1]):
        task.route_to = [tasks[index + 1].agent]
    return tasks


def decompose_task(query: str, forum_analysis: dict) -> dict:
    task_type = infer_task_type(query)
    variables = infer_variables(query)
    requirements = infer_requirements(query, task_type, variables)
    forum_needs = forum_analysis.get("research_needs", [])
    tasks = build_agent_tasks(query, requirements, forum_needs)
    return {
        "task_type": task_type,
        "query_requirements": requirements,
        "variables": variables,
        "agent_tasks": [asdict(task) for task in tasks],
        "routing_graph": [
            {"from": task.agent, "to": next_agent, "reason": task.reason}
            for task in tasks
            for next_agent in task.route_to
        ],
        "run_order": [task.agent for task in tasks],
        "forum_driven_needs": forum_needs,
    }
