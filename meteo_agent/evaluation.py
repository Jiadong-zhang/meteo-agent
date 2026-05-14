from __future__ import annotations

import argparse
import csv
import json
import re
import time
from collections import Counter
from pathlib import Path

from .workflow import run_workflow


STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "this",
    "that",
    "以及",
    "然后",
    "首先",
    "最后",
    "可以",
    "需要",
    "如果",
    "应该",
}


def read_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    return records


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9_\-]+|[\u4e00-\u9fff]{2,}", text or "")
    return [token.lower() for token in tokens if token.lower() not in STOPWORDS and len(token) >= 2]


def keyword_overlap(gold: str, prediction: str, top_k: int = 30) -> dict:
    gold_counts = Counter(tokenize(gold))
    pred_tokens = set(tokenize(prediction))
    gold_keywords = [token for token, _ in gold_counts.most_common(top_k)]
    hit = [token for token in gold_keywords if token in pred_tokens]
    recall = len(hit) / max(len(gold_keywords), 1)
    return {"gold_keywords": gold_keywords, "hits": hit, "keyword_recall": round(recall, 4)}


def stringify_trace_output(output) -> str:
    if isinstance(output, str):
        return output
    return json.dumps(output, ensure_ascii=False, default=str)


def expected_agents_from_trace(trace_agents: list[str], traces, enable_research: bool) -> list[str]:
    decomposer = next((trace for trace in traces if trace.agent == "DecomposerAgent"), None)
    planned: list[str] = []
    if decomposer and isinstance(decomposer.output, dict):
        planned = [str(agent) for agent in decomposer.output.get("run_order", []) if agent]
    if not planned:
        planned = list(trace_agents)
    if not enable_research:
        planned = [agent for agent in planned if agent != "DeepResearchAgent"]
    for always_agent in ["DecomposerAgent", "ForumAnalysisAgent", "ReportAgent"]:
        if always_agent in trace_agents and always_agent not in planned:
            planned.append(always_agent)
    return list(dict.fromkeys(planned))


def evaluate_record(record: dict, index: int, output_dir: Path, enable_research: bool) -> dict:
    query = record.get("query") or record.get("title") or ""
    gold_answer = "\n".join(
        [
            record.get("answer", ""),
            "\n".join(record.get("answer_steps", []) or []),
        ]
    )
    started = time.perf_counter()
    result = run_workflow(
        query=query,
        forum_posts_path=Path("data/sample_forum_posts.jsonl"),
        output_dir=output_dir / f"case_{index:03d}",
        use_llm=False,
        enable_research=enable_research,
        trust_env_proxy=False,
    )
    latency = time.perf_counter() - started
    trace_text = "\n".join(stringify_trace_output(trace.output) for trace in result.traces)
    prediction = f"{result.report}\n{trace_text}"
    overlap = keyword_overlap(gold_answer, prediction)

    trace_agents = [trace.agent for trace in result.traces]
    expected_agents = expected_agents_from_trace(trace_agents, result.traces, enable_research)
    completed_expected_agents = [agent for agent in expected_agents if agent in trace_agents]
    missing_expected_agents = [agent for agent in expected_agents if agent not in trace_agents]
    routing_completion_rate = len(completed_expected_agents) / max(len(expected_agents), 1)
    process_errors = []
    for trace in result.traces:
        if isinstance(trace.output, dict) and trace.output.get("errors"):
            process_errors.append({"agent": trace.agent, "errors": trace.output.get("errors")})

    return {
        "case_id": index,
        "query": query[:300],
        "latency_seconds": round(latency, 3),
        "trace_len": len(result.traces),
        "agents": trace_agents,
        "expected_agents": expected_agents,
        "completed_expected_agents": completed_expected_agents,
        "missing_expected_agents": missing_expected_agents,
        "routing_completion_rate": round(routing_completion_rate, 4),
        "has_decomposer": "DecomposerAgent" in trace_agents,
        "has_deep_research": "DeepResearchAgent" in trace_agents,
        "has_dataset_agent": "DatasetSearchAgent" in trace_agents,
        "has_code_agent": "CodeAgent" in trace_agents,
        "has_report": bool(result.report.strip()),
        "process_error_count": len(process_errors),
        "process_errors": process_errors,
        **overlap,
    }


def summarize(rows: list[dict], benchmark_size: int, enable_research: bool) -> dict:
    if not rows:
        return {"benchmark_size": benchmark_size, "evaluated": 0}
    return {
        "benchmark_size": benchmark_size,
        "evaluated": len(rows),
        "enable_research": enable_research,
        "avg_keyword_recall": round(sum(row["keyword_recall"] for row in rows) / len(rows), 4),
        "avg_latency_seconds": round(sum(row["latency_seconds"] for row in rows) / len(rows), 3),
        "avg_trace_len": round(sum(row["trace_len"] for row in rows) / len(rows), 3),
        "avg_routing_completion_rate": round(
            sum(row["routing_completion_rate"] for row in rows) / len(rows), 4
        ),
        "agent_success_rate": {
            "decomposer": round(sum(bool(row["has_decomposer"]) for row in rows) / len(rows), 4),
            "deep_research": round(sum(bool(row["has_deep_research"]) for row in rows) / len(rows), 4),
            "dataset_agent": round(sum(bool(row["has_dataset_agent"]) for row in rows) / len(rows), 4),
            "code_agent": round(sum(bool(row["has_code_agent"]) for row in rows) / len(rows), 4),
            "report": round(sum(bool(row["has_report"]) for row in rows) / len(rows), 4),
        },
        "agent_invocation_rate": {
            "decomposer": round(sum(bool(row["has_decomposer"]) for row in rows) / len(rows), 4),
            "deep_research": round(sum(bool(row["has_deep_research"]) for row in rows) / len(rows), 4),
            "dataset_agent": round(sum(bool(row["has_dataset_agent"]) for row in rows) / len(rows), 4),
            "code_agent": round(sum(bool(row["has_code_agent"]) for row in rows) / len(rows), 4),
            "report": round(sum(bool(row["has_report"]) for row in rows) / len(rows), 4),
        },
        "total_process_errors": sum(row["process_error_count"] for row in rows),
        "error_agent_counts": Counter(
            error["agent"] for row in rows for error in row.get("process_errors", [])
        ).most_common(),
    }


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "case_id",
        "query",
        "latency_seconds",
        "trace_len",
        "agents",
        "expected_agents",
        "completed_expected_agents",
        "missing_expected_agents",
        "routing_completion_rate",
        "has_decomposer",
        "has_deep_research",
        "has_dataset_agent",
        "has_code_agent",
        "has_report",
        "process_error_count",
        "process_errors",
        "keyword_recall",
        "gold_keywords",
        "hits",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fields})


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", type=Path, default=Path("data/qxhome_qa_benchmark.jsonl"))
    parser.add_argument("--out-dir", type=Path, default=Path("outputs/evaluation"))
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--enable-research", action="store_true")
    args = parser.parse_args(argv)

    records = read_jsonl(args.benchmark)[: args.limit]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    rows = [evaluate_record(record, index + 1, args.out_dir / "cases", args.enable_research) for index, record in enumerate(records)]
    summary = summarize(rows, benchmark_size=len(records), enable_research=args.enable_research)

    (args.out_dir / "evaluation_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.out_dir / "evaluation_cases.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(rows, args.out_dir / "evaluation_cases.csv")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
