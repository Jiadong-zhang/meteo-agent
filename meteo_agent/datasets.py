from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path


CATALOG_PATH = Path(__file__).resolve().parent.parent / "configs" / "dataset_catalog.json"


@dataclass
class DatasetCandidate:
    name: str
    score: int
    reason: str
    access: str
    provider: str
    notes: str


TASK_KEYWORDS = {
    "downscaling": ["降尺度", "downscaling", "高分辨率", "区域"],
    "forecast": ["预报", "forecast", "短期", "短时", "天气"],
    "assimilation": ["同化", "订正", "背景场", "站点", "栅格", "nudging", "analysis"],
    "extreme": ["极值", "极端", "高温", "暴雨", "干旱", "SPI", "SPEI"],
    "model_ensemble": ["多模式", "集合", "CMIP", "未来", "情景", "SSP"],
}

VARIABLE_KEYWORDS = {
    "precipitation": ["降水", "precip", "rain", "rainfall", "SPI", "SPEI", "暴雨"],
    "temperature": ["气温", "温度", "temperature", "高温", "低温", "热浪"],
    "wind": ["风", "wind", "风速", "风向"],
    "humidity": ["湿度", "humidity", "水汽"],
    "pressure": ["气压", "pressure", "位势高度", "geopotential"],
    "station observations": ["站点", "观测", "station"],
}


def load_catalog(path: Path = CATALOG_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def infer_task_tags(query: str) -> list[str]:
    tags = []
    lowered = query.lower()
    for tag, keywords in TASK_KEYWORDS.items():
        if any(keyword.lower() in lowered for keyword in keywords):
            tags.append(tag)
    return tags or ["general"]


def infer_variables(query: str) -> list[str]:
    variables = []
    lowered = query.lower()
    for variable, keywords in VARIABLE_KEYWORDS.items():
        if any(keyword.lower() in lowered for keyword in keywords):
            variables.append(variable)
    return variables


def select_datasets(query: str, top_k: int = 4, catalog: list[dict] | None = None) -> list[DatasetCandidate]:
    catalog = catalog or load_catalog()
    task_tags = infer_task_tags(query)
    variables = infer_variables(query)
    lowered = query.lower()
    candidates: list[DatasetCandidate] = []

    for item in catalog:
        score = 0
        reasons: list[str] = []

        for variable in variables:
            if variable in [v.lower() for v in item["variables"]]:
                score += 3
                reasons.append(f"覆盖变量 {variable}")

        best_for = " ".join(item["best_for"]).lower()
        notes = item["notes"].lower()
        for tag in task_tags:
            tag_text = tag.replace("_", " ")
            if tag_text in best_for or any(k.lower() in best_for + notes for k in TASK_KEYWORDS.get(tag, [])):
                score += 4
                reasons.append(f"适配任务 {tag}")

        if any(word in lowered for word in ["中国", "华北", "站点", "业务", "天擎"]) and "CMA" in item["name"]:
            score += 4
            reasons.append("适合中国业务/站点授权数据")

        if any(word in lowered for word in ["现场", "演示", "快速", "demo"]) and "API" in item["access"]:
            score += 2
            reasons.append("API 友好，便于演示")

        if re.search(r"cmip|ssp|未来|情景|多模式", lowered) and "CMIP6" in item["name"]:
            score += 6
            reasons.append("多模式/情景任务首选")

        if score:
            candidates.append(
                DatasetCandidate(
                    name=item["name"],
                    score=score,
                    reason="；".join(dict.fromkeys(reasons)) or "通用气象数据源",
                    access=item["access"],
                    provider=item["provider"],
                    notes=item["notes"],
                )
            )

    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates[:top_k]


def recommend_processing_plan(query: str) -> list[str]:
    tags = infer_task_tags(query)
    variables = infer_variables(query)
    steps = ["检查变量、单位、时间范围、空间范围和缺测值。"]

    if "assimilation" in tags:
        steps.extend(
            [
                "选择背景场：优先 ERA5/GFS/WRF 输出，统一到目标网格。",
                "站点观测质控：去除重复站、异常值和明显错误单位。",
                "站点转栅格：用 IDW 或 Kriging 生成观测分析场。",
                "同化/订正：用 nudging 或 bias correction 融合背景场与观测场。",
                "评估：留一站点交叉验证，计算 MAE/RMSE/Bias。",
            ]
        )
    if "model_ensemble" in tags:
        steps.extend(
            [
                "筛选模式：变量完整、历史时段覆盖、目标区域分辨率合适。",
                "统一模式网格和日历，按历史表现给权重或做等权集合。",
                "输出多模式均值、不确定性范围和模式排名。",
            ]
        )
    if "extreme" in tags:
        steps.extend(
            [
                "计算百分位阈值或业务阈值。",
                "输出极值频次、强度、持续时间和趋势。",
            ]
        )
    if "precipitation" in variables:
        steps.append("降水变量通常偏态且零值多，建议增加 log1p/Gamma/经验分布标准化诊断。")
    return steps

