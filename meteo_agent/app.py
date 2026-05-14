from __future__ import annotations

import json
import re
from pathlib import Path
from queue import Queue
from threading import Thread
from typing import Any
from urllib.parse import quote
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .forum import analyze_posts, read_jsonl
from .llm import DEFAULT_CHAT_COMPLETIONS_URL, DEFAULT_MODEL_NAME, ChatCompletionsClient
from .research import DEFAULT_CROSSREF_MAILTO
from .workflow import WorkflowResult, run_workflow, workflow_payload


ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
ACTIVE_REVISIONS: dict[str, str] = {}


class WorkflowRequest(BaseModel):
    query: str = Field(..., min_length=2)
    forum_posts_path: str = "data/sample_forum_posts.jsonl"
    use_llm: bool = True
    llm_token: str = ""
    enable_research: bool = True
    openalex_api_key: str = ""
    crossref_mailto: str = DEFAULT_CROSSREF_MAILTO
    semantic_scholar_api_key: str = ""
    trust_env_proxy: bool = False
    run_id: str = ""
    revision_id: str = ""
    restart_from_agent: str = ""
    correction_instruction: str = ""
    preserved_traces: list[dict[str, Any]] = Field(default_factory=list)


class StepAskRequest(BaseModel):
    query: str = Field(..., min_length=2)
    question: str = Field(..., min_length=2)
    trace: dict[str, Any]
    upstream_traces: list[dict[str, Any]] = Field(default_factory=list)
    use_llm: bool = True
    llm_token: str = ""
    llm_endpoint: str = DEFAULT_CHAT_COMPLETIONS_URL
    model_name: str = DEFAULT_MODEL_NAME
    trust_env_proxy: bool = False


def _safe_path(path_text: str, base: Path = ROOT) -> Path:
    path = (base / path_text).resolve() if not Path(path_text).is_absolute() else Path(path_text).resolve()
    if base.resolve() not in path.parents and path != base.resolve():
        raise HTTPException(status_code=400, detail="Path is outside the project workspace.")
    return path


def _safe_id(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", value.strip())
    return cleaned[:80] or fallback


def _run_output_dir(run_id: str, revision_id: str) -> Path:
    return OUTPUT_DIR / "runs" / _safe_id(run_id, "run") / _safe_id(revision_id, "rev-1")


def _trace_to_dict(trace: Any) -> dict:
    return {
        "agent": trace.agent,
        "action": trace.action,
        "output": trace.output,
        "status": getattr(trace, "status", "done"),
        "step_id": getattr(trace, "step_id", ""),
        "revision_id": getattr(trace, "revision_id", "rev-1"),
        "superseded": getattr(trace, "superseded", False),
    }


def _artifact_urls(artifacts: dict[str, str]) -> dict[str, str]:
    urls: dict[str, str] = {}
    for name, path_text in artifacts.items():
        path = Path(path_text)
        if path.suffix.lower() not in {".png", ".json"}:
            continue
        try:
            rel = path.resolve().relative_to(OUTPUT_DIR.resolve())
            urls[name] = f"/api/artifacts/{quote(rel.as_posix(), safe='/')}"
        except ValueError:
            urls[name] = f"/api/artifacts/{quote(path.name)}"
    return urls


def _payload_from_result(result: WorkflowResult) -> dict:
    payload = workflow_payload(
        result.user_query,
        result.traces,
        result.report,
        result.artifacts,
        result.run_id,
        result.revision_id,
        result.correction_instruction,
    )
    payload["artifact_urls"] = _artifact_urls(result.artifacts)
    return payload


def _write_latest(result: WorkflowResult) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "workflow_result.json").write_text(
        json.dumps(_payload_from_result(result), ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


def _with_artifact_urls(payload: dict) -> dict:
    data = payload.get("data")
    if isinstance(data, dict):
        data["artifact_urls"] = _artifact_urls(data.get("artifacts", {}))
    return payload


def _build_step_fallback_answer(request: StepAskRequest) -> str:
    trace = request.trace
    output = trace.get("output", {})
    upstream_agents = [item.get("agent", "") for item in request.upstream_traces][-4:]
    if isinstance(output, dict):
        output_keys = ", ".join(list(output.keys())[:8]) or "无结构化字段"
        message = output.get("message", "")
    elif isinstance(output, list):
        output_keys = f"{len(output)} 个列表项"
        message = ""
    else:
        output_keys = str(output)[:160]
        message = ""

    return "\n".join(
        [
            f"你问的是 {trace.get('agent', 'Agent')} 这一步。",
            f"它在当前 workflow 里的动作是：{trace.get('action', '')}。",
            f"它接收的上游上下文主要来自：{', '.join(upstream_agents) or '用户原始问题'}。",
            f"它已经输出的关键信息包括：{output_keys}。",
            message,
            "",
            "如果你觉得这一步的假设或数据选择有问题，可以点“从这一步纠偏”，把你的新约束写进去，系统会保留它之前的步骤并从这里重新跑后续。",
        ]
    ).strip()


app = FastAPI(title="MeteoAgent", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "app": "MeteoAgent"}


@app.get("/api/forum-analysis")
def forum_analysis(path: str = "data/sample_forum_posts.jsonl") -> dict:
    posts_path = _safe_path(path)
    if not posts_path.exists():
        raise HTTPException(status_code=404, detail=f"Forum posts file not found: {path}")
    return analyze_posts(read_jsonl(posts_path))


@app.post("/api/agent-step/ask")
def ask_agent_step(request: StepAskRequest) -> dict:
    fallback = _build_step_fallback_answer(request)
    if not request.use_llm:
        return {"answer": fallback, "used_llm": False}

    llm = ChatCompletionsClient(
        token=request.llm_token,
        model=request.model_name,
        endpoint=request.llm_endpoint,
        trust_env_proxy=request.trust_env_proxy,
    )
    answer = llm.complete_text(
        system=(
            "你是气象多智能体工作流的解释助手。"
            "用户正在观察某个 agent step 的 trace。"
            "请只解释这一步为什么这么做、用了什么输入、输出会如何传给后续。"
            "不要改写主流程，不要声称已经重新运行。"
        ),
        user=json.dumps(
            {
                "query": request.query,
                "question": request.question,
                "trace": request.trace,
                "upstream_traces": request.upstream_traces[-5:],
            },
            ensure_ascii=False,
            default=str,
        ),
        fallback=fallback,
    )
    return {"answer": answer.text, "used_llm": answer.used_llm, "model": answer.model, "endpoint": answer.endpoint}


@app.post("/api/workflows")
def create_workflow(request: WorkflowRequest) -> dict:
    posts_path = _safe_path(request.forum_posts_path)
    if not posts_path.exists():
        raise HTTPException(status_code=404, detail=f"Forum posts file not found: {request.forum_posts_path}")

    run_id = _safe_id(request.run_id, f"run-{uuid4().hex[:8]}")
    revision_id = _safe_id(request.revision_id, "rev-1")
    ACTIVE_REVISIONS[run_id] = revision_id
    result = run_workflow(
        query=request.query,
        forum_posts_path=posts_path,
        output_dir=_run_output_dir(run_id, revision_id),
        use_llm=request.use_llm,
        llm_token=request.llm_token,
        enable_research=request.enable_research,
        openalex_api_key=request.openalex_api_key,
        crossref_mailto=request.crossref_mailto,
        semantic_scholar_api_key=request.semantic_scholar_api_key,
        trust_env_proxy=request.trust_env_proxy,
        run_id=run_id,
        revision_id=revision_id,
        restart_from_agent=request.restart_from_agent or None,
        correction_instruction=request.correction_instruction,
        base_traces=request.preserved_traces,
    )
    if ACTIVE_REVISIONS.get(run_id) == revision_id:
        _write_latest(result)
    return _payload_from_result(result)


@app.post("/api/workflows/stream")
def stream_workflow(request: WorkflowRequest):
    posts_path = _safe_path(request.forum_posts_path)
    if not posts_path.exists():
        raise HTTPException(status_code=404, detail=f"Forum posts file not found: {request.forum_posts_path}")

    run_id = _safe_id(request.run_id, f"run-{uuid4().hex[:8]}")
    revision_id = _safe_id(request.revision_id, "rev-1")
    ACTIVE_REVISIONS[run_id] = revision_id
    queue: Queue[dict | None] = Queue()

    def push(event: dict) -> None:
        queue.put(_with_artifact_urls(event))

    def worker() -> None:
        try:
            result = run_workflow(
                query=request.query,
                forum_posts_path=posts_path,
                output_dir=_run_output_dir(run_id, revision_id),
                use_llm=request.use_llm,
                llm_token=request.llm_token,
                enable_research=request.enable_research,
                openalex_api_key=request.openalex_api_key,
                crossref_mailto=request.crossref_mailto,
                semantic_scholar_api_key=request.semantic_scholar_api_key,
                trust_env_proxy=request.trust_env_proxy,
                event_callback=push,
                run_id=run_id,
                revision_id=revision_id,
                restart_from_agent=request.restart_from_agent or None,
                correction_instruction=request.correction_instruction,
                base_traces=request.preserved_traces,
            )
            if ACTIVE_REVISIONS.get(run_id) == revision_id:
                _write_latest(result)
        except Exception as exc:
            push(
                {
                    "event": "workflow_error",
                    "message": str(exc),
                    "run_id": run_id,
                    "revision_id": revision_id,
                    "data": {
                        "run_id": run_id,
                        "revision_id": revision_id,
                        "user_query": request.query,
                        "traces": [],
                        "report": "",
                    },
                }
            )
        finally:
            queue.put(None)

    Thread(target=worker, daemon=True).start()

    def stream():
        while True:
            event = queue.get()
            if event is None:
                break
            yield json.dumps(event, ensure_ascii=False, default=str) + "\n"

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.get("/api/workflows/latest")
def latest_workflow() -> dict:
    path = OUTPUT_DIR / "workflow_result.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="No workflow has been run yet.")
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["artifact_urls"] = _artifact_urls(payload.get("artifacts", {}))
    return payload


@app.get("/api/artifacts/{artifact_path:path}")
def get_artifact(artifact_path: str):
    path = (OUTPUT_DIR / artifact_path).resolve()
    if OUTPUT_DIR.resolve() not in path.parents and path != OUTPUT_DIR.resolve():
        raise HTTPException(status_code=400, detail="Invalid artifact path.")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return FileResponse(path)


if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
