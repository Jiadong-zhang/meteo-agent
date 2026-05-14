from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Any
from uuid import uuid4

from .assimilation import run_station_grid_assimilation, save_assimilation_plot
from .datasets import recommend_processing_plan
from .dataset_search import run_dataset_search_agent
from .decomposer import decompose_task
from .forum import ForumPost, analyze_posts, read_jsonl
from .llm import DEFAULT_CHAT_COMPLETIONS_URL, DEFAULT_MODEL_NAME, ChatCompletionsClient
from .research import DEFAULT_CROSSREF_MAILTO, ResearchApiConfig, run_deep_research


GENERATED_ASSIMILATION_CODE = """import pandas as pd
from meteo_agent.assimilation import idw_to_grid, nudging_analysis, evaluate_against_stations

# 1. Load model background field and station observations.
# background: 2D grid from ERA5/GFS/WRF
# stations: columns = lat, lon, obs

obs_grid = idw_to_grid(stations, lat_grid, lon_grid, value_col="obs", power=2.0)
analysis = nudging_analysis(background, obs_grid, alpha=0.65)
metrics = evaluate_against_stations(analysis, lat_grid, lon_grid, stations)
print(metrics)
"""


AGENT_SEQUENCE = [
    "DecomposerAgent",
    "ForumAnalysisAgent",
    "DeepResearchAgent",
    "DatasetSearchAgent",
    "ProcessingPlannerAgent",
    "CodeAgent",
    "ReportAgent",
]


@dataclass
class AgentTrace:
    agent: str
    action: str
    output: dict | list | str
    status: str = "done"
    step_id: str = ""
    revision_id: str = "rev-1"
    superseded: bool = False


@dataclass
class WorkflowResult:
    user_query: str
    traces: list[AgentTrace]
    report: str
    artifacts: dict[str, str]
    run_id: str = ""
    revision_id: str = "rev-1"
    correction_instruction: str = ""


WorkflowEventCallback = Callable[[dict], None]


def workflow_payload(
    query: str,
    traces: list[AgentTrace],
    report: str,
    artifacts: dict[str, str],
    run_id: str = "",
    revision_id: str = "rev-1",
    correction_instruction: str = "",
) -> dict:
    return {
        "run_id": run_id,
        "revision_id": revision_id,
        "active_revision_id": revision_id,
        "user_query": query,
        "traces": [asdict(trace) for trace in traces],
        "report": report,
        "artifacts": artifacts,
        "correction_instruction": correction_instruction,
    }


def write_workflow_result(result: WorkflowResult, output_dir: Path) -> None:
    result_path = output_dir / "workflow_result.json"
    result_path.write_text(
        json.dumps(
            workflow_payload(
                result.user_query,
                result.traces,
                result.report,
                result.artifacts,
                result.run_id,
                result.revision_id,
                result.correction_instruction,
            ),
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )


def plan_task(query: str, forum_analysis: dict) -> dict:
    """Compatibility wrapper for older scripts that imported plan_task."""
    return decompose_task(query, forum_analysis)


def _coerce_trace(item: dict[str, Any], revision_id: str) -> AgentTrace:
    agent = str(item.get("agent", ""))
    return AgentTrace(
        agent=agent,
        action=str(item.get("action", "")),
        output=item.get("output", {}),
        status=str(item.get("status") or "done"),
        step_id=str(item.get("step_id") or f"{revision_id}:{agent or 'step'}:{uuid4().hex[:8]}"),
        revision_id=str(item.get("revision_id") or revision_id),
        superseded=bool(item.get("superseded", False)),
    )


def _latest_output(traces: list[AgentTrace], agent: str, default=None):
    for trace in reversed(traces):
        if trace.agent == agent and not trace.superseded:
            return trace.output
    return default


def _agent_position(agent: str | None) -> int:
    if not agent:
        return 0
    try:
        return AGENT_SEQUENCE.index(agent)
    except ValueError:
        return 0


def _dataset_terms(research_result: dict) -> list[str]:
    terms: list[str] = []
    for item in research_result.get("dataset_mentions", []):
        if isinstance(item, (list, tuple)) and item:
            terms.append(str(item[0]))
        elif isinstance(item, dict):
            terms.append(str(item.get("dataset") or item.get("name") or item))
        elif item:
            terms.append(str(item))
    return terms


def build_rule_report(query: str, traces: list[AgentTrace], artifacts: dict[str, str]) -> str:
    dataset_trace = next((trace for trace in traces if trace.agent == "DatasetSearchAgent"), None)
    research_trace = next((trace for trace in traces if trace.agent == "DeepResearchAgent"), None)
    code_trace = next((trace for trace in traces if trace.agent == "CodeAgent"), None)

    dataset_output = dataset_trace.output if dataset_trace and isinstance(dataset_trace.output, dict) else {}
    research = research_trace.output if research_trace and isinstance(research_trace.output, dict) else {}
    code_output = code_trace.output if code_trace and isinstance(code_trace.output, dict) else {}
    metrics = code_output.get("metrics", {})

    datasets = dataset_output.get("local_recommendations", []) if isinstance(dataset_output, dict) else []
    web_datasets = dataset_output.get("web_dataset_results", []) if isinstance(dataset_output, dict) else []

    lines = [
        f"任务：{query}",
        "",
        "文献调研：",
        f"- 检索式：{'; '.join(research.get('queries', [])) or '未运行'}",
        f"- 筛选：{research.get('screening', {})}",
        f"- 返回论文：{len(research.get('papers', []))} 篇",
        f"- 数据集提及：{research.get('dataset_mentions', [])[:6]}",
        "",
        "论文输入/输出/data 摘要：",
    ]
    for summary in research.get("input_output_summaries", [])[:4]:
        io_data = summary.get("input_output_data", {})
        lines.append(
            f"- {summary.get('title', '')}: input={io_data.get('input_data', [])}; "
            f"output={io_data.get('output_data', [])}; data={io_data.get('data_sources', [])}"
        )

    lines.extend(["", "建议数据源："])
    for item in datasets:
        lines.append(f"- {item.get('name', '')}：{item.get('reason', '')}；获取方式：{item.get('access', '')}。")
    for item in web_datasets[:6]:
        lines.append(f"- {item.get('dataset', '')} / {item.get('title', '')}：{item.get('url', '')}")

    lines.extend(
        [
            "",
            "处理建议：先完成变量/单位/时空范围检查，再做站点质控、站点转栅格、背景场融合和误差评估。",
            "",
            "本次示例结果：",
            f"- 背景场 RMSE：{metrics.get('background_vs_station', {}).get('rmse', 'NA')}",
            f"- 分析场 RMSE：{metrics.get('analysis_vs_station', {}).get('rmse', 'NA')}",
            f"- 输出图：{artifacts.get('assimilation_plot', '')}",
        ]
    )
    return "\n".join(lines)


def run_workflow(
    query: str,
    forum_posts_path: Path = Path("data/sample_forum_posts.jsonl"),
    output_dir: Path = Path("outputs"),
    use_llm: bool = True,
    llm_token: str | None = None,
    llm_endpoint: str = DEFAULT_CHAT_COMPLETIONS_URL,
    model_name: str = DEFAULT_MODEL_NAME,
    enable_research: bool = True,
    openalex_api_key: str = "",
    crossref_mailto: str = DEFAULT_CROSSREF_MAILTO,
    semantic_scholar_api_key: str = "",
    trust_env_proxy: bool = False,
    event_callback: WorkflowEventCallback | None = None,
    run_id: str | None = None,
    revision_id: str | None = None,
    restart_from_agent: str | None = None,
    correction_instruction: str = "",
    base_traces: list[dict] | None = None,
) -> WorkflowResult:
    run_id = run_id or f"run-{uuid4().hex[:8]}"
    revision_id = revision_id or "rev-1"
    correction_instruction = correction_instruction.strip()
    restart_position = _agent_position(restart_from_agent)
    working_query = query
    if correction_instruction:
        working_query = (
            f"{query}\n\nHuman correction from {restart_from_agent or 'workflow'}: "
            f"{correction_instruction}"
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    traces: list[AgentTrace] = [_coerce_trace(item, revision_id) for item in (base_traces or [])]
    artifacts: dict[str, str] = {}
    report = ""

    def emit(event: str, **payload: dict) -> None:
        if event_callback:
            event_callback({"event": event, "run_id": run_id, "revision_id": revision_id, **payload})

    def snapshot(extra_trace: AgentTrace | None = None) -> dict:
        visible_traces = traces + ([extra_trace] if extra_trace else [])
        return workflow_payload(query, visible_traces, report, artifacts, run_id, revision_id, correction_instruction)

    def should_run(agent: str) -> bool:
        return _agent_position(agent) >= restart_position

    def running_trace(agent: str, action: str, output: dict) -> AgentTrace:
        running_output = dict(output)
        running_output.setdefault("status", "running")
        return AgentTrace(
            agent=agent,
            action=action,
            output=running_output,
            status="running",
            step_id=f"{revision_id}:{agent}:{uuid4().hex[:8]}",
            revision_id=revision_id,
        )

    def emit_agent_start(agent: str, action: str, message: str) -> None:
        emit("agent_start", agent=agent, action=action, data=snapshot(running_trace(agent, action, {"message": message})))

    def emit_agent_progress(agent: str, action: str, output: dict) -> None:
        emit("agent_progress", agent=agent, action=action, data=snapshot(running_trace(agent, action, output)))

    def add_trace(agent: str, action: str, output: dict | list | str) -> None:
        trace = AgentTrace(
            agent=agent,
            action=action,
            output=output,
            status="done",
            step_id=f"{revision_id}:{agent}:{uuid4().hex[:8]}",
            revision_id=revision_id,
        )
        traces.append(trace)
        emit("agent_done", agent=agent, action=action, trace=asdict(trace), data=snapshot())

    emit("workflow_start", data=snapshot())

    posts: list[ForumPost] = read_jsonl(forum_posts_path)
    forum_analysis = _latest_output(traces, "ForumAnalysisAgent")
    if not isinstance(forum_analysis, dict) or should_run("ForumAnalysisAgent") or should_run("DecomposerAgent"):
        forum_analysis = analyze_posts(posts)
        if correction_instruction and should_run("ForumAnalysisAgent"):
            forum_analysis = dict(forum_analysis)
            forum_analysis["human_correction"] = correction_instruction

    forum_analysis_path = output_dir / "forum_analysis.json"
    forum_analysis_path.write_text(json.dumps(forum_analysis, ensure_ascii=False, indent=2), encoding="utf-8")
    artifacts["forum_analysis"] = str(forum_analysis_path)

    plan = _latest_output(traces, "DecomposerAgent")
    if should_run("DecomposerAgent") or not isinstance(plan, dict):
        emit_agent_start(
            "DecomposerAgent",
            "understand_and_route_task",
            "Analyze the user task and route it to the right downstream agents.",
        )
        plan = decompose_task(working_query, forum_analysis)
        if correction_instruction:
            plan = dict(plan)
            plan["human_correction"] = correction_instruction
        add_trace("DecomposerAgent", "understand_and_route_task", plan)

    if should_run("ForumAnalysisAgent"):
        add_trace("ForumAnalysisAgent", "analyze_public_questions", forum_analysis)

    run_order = set(plan.get("run_order", [])) if isinstance(plan, dict) else set(AGENT_SEQUENCE)
    llm = (
        ChatCompletionsClient(
            token=llm_token,
            model=model_name,
            endpoint=llm_endpoint,
            trust_env_proxy=trust_env_proxy,
        )
        if use_llm
        else None
    )

    research_result = _latest_output(traces, "DeepResearchAgent", {})
    if not isinstance(research_result, dict) or should_run("DeepResearchAgent"):
        research_result = {}
    force_research = restart_from_agent == "DeepResearchAgent"
    if (enable_research or force_research) and "DeepResearchAgent" in run_order and should_run("DeepResearchAgent"):
        emit_agent_start(
            "DeepResearchAgent",
            "generate_queries_and_search_literature_apis",
            "Generate search queries and retrieve literature evidence.",
        )

        def research_progress(stage: str, output: dict) -> None:
            emit_agent_progress("DeepResearchAgent", stage, output)

        research_result = run_deep_research(
            working_query,
            llm=llm,
            api_config=ResearchApiConfig(
                openalex_api_key=openalex_api_key,
                crossref_mailto=crossref_mailto or DEFAULT_CROSSREF_MAILTO,
                semantic_scholar_api_key=semantic_scholar_api_key,
                trust_env_proxy=trust_env_proxy,
            ),
            download_dir=output_dir / "papers",
            progress_callback=research_progress,
        )
        research_path = output_dir / "research_results.json"
        research_path.write_text(json.dumps(research_result, ensure_ascii=False, indent=2), encoding="utf-8")
        artifacts["research_results"] = str(research_path)
        add_trace("DeepResearchAgent", "generate_queries_and_search_literature_apis", research_result)

    dataset_result = _latest_output(traces, "DatasetSearchAgent", {})
    if not isinstance(dataset_result, dict) or should_run("DatasetSearchAgent"):
        dataset_result = {}
    if "DatasetSearchAgent" in run_order and should_run("DatasetSearchAgent"):
        dataset_context = " ".join(_dataset_terms(research_result))
        emit_agent_start(
            "DatasetSearchAgent",
            "validate_and_search_datasets",
            "Validate dataset hints and search for usable data sources.",
        )
        dataset_result = run_dataset_search_agent(
            f"{working_query} {dataset_context}",
            research_result,
            config=ResearchApiConfig(
                openalex_api_key=openalex_api_key,
                crossref_mailto=crossref_mailto or DEFAULT_CROSSREF_MAILTO,
                semantic_scholar_api_key=semantic_scholar_api_key,
                trust_env_proxy=trust_env_proxy,
            ),
        )
        add_trace("DatasetSearchAgent", "validate_and_search_datasets", dataset_result)

    processing_plan = _latest_output(traces, "ProcessingPlannerAgent", [])
    if not isinstance(processing_plan, list) or should_run("ProcessingPlannerAgent"):
        processing_plan = []
    if "ProcessingPlannerAgent" in run_order and should_run("ProcessingPlannerAgent"):
        emit_agent_start(
            "ProcessingPlannerAgent",
            "recommend_processing_plan",
            "Plan quality control, processing, and evaluation steps.",
        )
        processing_plan = recommend_processing_plan(working_query)
        add_trace("ProcessingPlannerAgent", "recommend_processing_plan", processing_plan)

    metrics = {}
    if "CodeAgent" in run_order and should_run("CodeAgent"):
        emit_agent_start(
            "CodeAgent",
            "run_station_to_grid_nudging_demo",
            "Run station-to-grid nudging demo and generate figures.",
        )
        assimilation_result = run_station_grid_assimilation(alpha=0.65)
        plot_path = output_dir / "assimilated_field.png"
        save_assimilation_plot(assimilation_result, plot_path)
        metrics = assimilation_result.metrics
        artifacts["assimilation_plot"] = str(plot_path)
        add_trace(
            "CodeAgent",
            "run_station_to_grid_nudging_demo",
            {
                "metrics": metrics,
                "method": "IDW station-to-grid + nudging analysis",
                "alpha": 0.65,
                "generated_code": GENERATED_ASSIMILATION_CODE,
            },
        )
    else:
        code_result = _latest_output(traces, "CodeAgent", {})
        if isinstance(code_result, dict):
            metrics = code_result.get("metrics", {})

    artifacts["workflow_result"] = str(output_dir / "workflow_result.json")
    rule_report = build_rule_report(working_query, traces, artifacts)

    if should_run("ReportAgent"):
        emit_agent_start(
            "ReportAgent",
            "summarize_with_chat_completions_or_rules",
            "Summarize trace, literature, datasets, plan, code, and figures.",
        )

    if should_run("ReportAgent") and use_llm and llm:
        report_result = llm.complete_text(
            system=(
                "你是气象科研多智能体系统的报告 agent。"
                "请用中文给出简洁、可展示的实验运行总结。"
            ),
            user=json.dumps(
                {
                    "query": working_query,
                    "human_correction": correction_instruction,
                    "plan": plan,
                    "forum_analysis": forum_analysis,
                    "deep_research": research_result,
                    "datasets": dataset_result,
                    "processing_plan": processing_plan,
                    "metrics": metrics,
                },
                ensure_ascii=False,
            ),
            fallback=rule_report,
        )
        report = report_result.text
        add_trace(
            "ReportAgent",
            "summarize_with_chat_completions_or_rules",
            {
                "used_llm": report_result.used_llm,
                "model": report_result.model,
                "endpoint": report_result.endpoint,
                "token_source": "request_token" if llm_token else "env_or_none",
            },
        )
    elif should_run("ReportAgent"):
        report = rule_report
        add_trace("ReportAgent", "summarize_with_rules", {"used_llm": False})
    else:
        report = rule_report

    result = WorkflowResult(
        user_query=query,
        traces=traces,
        report=report,
        artifacts=artifacts,
        run_id=run_id,
        revision_id=revision_id,
        correction_instruction=correction_instruction,
    )
    write_workflow_result(result, output_dir)
    emit(
        "workflow_done",
        data=workflow_payload(query, traces, report, artifacts, run_id, revision_id, correction_instruction),
    )
    return result
