# MeteoAgent

[中文说明 / Chinese README](README_CN.md)

MeteoAgent is a meteorology-oriented multi-agent prototype for automated literature review, dataset discovery, data-processing planning, lightweight assimilation demos, and workflow trace visualization. It is designed for meteorology students and early-stage research workflows where the hard part is often not only "what answer should I write?", but also "which dataset should I use, how should I process it, and why did the workflow make that choice?"

The system turns a natural-language research request, such as downscaling, forecast correction, station-to-grid assimilation, extreme-value analysis, or multi-model dataset selection, into an executable evidence chain:

```text
User query
  -> task decomposition
  -> forum/benchmark-driven need analysis
  -> literature research
  -> dataset search and validation
  -> processing plan
  -> Python demo / metrics / charts
  -> final report
```

## Features

- **DecomposerAgent**: parses each new query, extracts task type, variables, region, temporal scale, target outputs, and generates `run_order` plus a routing graph.
- **ForumAnalysisAgent**: analyzes public meteorology forum QA data to capture real student pain points such as data access, plotting code, interpolation, assimilation, extreme statistics, and Gamma / skewed-distribution processing.
- **DeepResearchAgent**: generates literature search queries, calls public literature APIs, screens papers, extracts input/output/data/method clues, and summarizes cross-paper patterns.
- **DatasetSearchAgent**: validates dataset hints from papers and the local catalog, then recommends practical data sources and access paths.
- **ProcessingPlannerAgent**: converts the research and dataset evidence into a concrete meteorological data-processing plan.
- **CodeAgent**: runs a lightweight IDW station-to-grid plus nudging-analysis demo, producing metrics, code, and charts.
- **ReportAgent**: summarizes trace, literature evidence, data sources, processing steps, generated code, and figures.
- **Frontend UI**: Elicit-style three-column interface: trace on the left, report in the center, datasets/papers/code/charts on the right.
- **Human-in-the-loop trace interaction**: click a completed agent step, ask a side question in a sub-session, or correct that step and rerun the downstream workflow.

## Project Structure

```text
live_benchmark_climate/
  meteo_agent/
    app.py              FastAPI APIs, streaming workflow, step QA, correction replay
    workflow.py         Multi-agent orchestration and run/revision/step state
    decomposer.py       Task understanding, decomposition, and agent routing
    research.py         DeepResearch literature search and paper evidence extraction
    dataset_search.py   Dataset validation and web/source search
    datasets.py         Local dataset catalog matching and processing-plan rules
    assimilation.py     Station-to-grid interpolation, nudging, metrics, and plots
    forum.py            Public forum crawling, forum analysis, QA benchmark building
    evaluation.py       Benchmark evaluation and process evaluation
  web/
    index.html          Frontend shell
    app.js              Streaming rendering, trace clicks, sub-session QA, correction replay
    styles.css          UI layout and component styling
  scripts/
    start_server.py     Start FastAPI + frontend in the background
    stop_server.py      Stop the background server
    run_server.py       Run the server in the foreground
    run_workflow.py     Run one workflow from the command line
    crawl_qxhome.py     Crawl public forum pages
    build_qa_benchmark.py Build the QA benchmark
    evaluate_benchmark.py Run benchmark evaluation
  data/
    qxhome_qa_benchmark.jsonl
    sample_forum_posts.jsonl
  configs/
    dataset_catalog.json
  outputs/
    runtime outputs, ignored by git
  deliverables/
    generated report and presentation artifacts, ignored by git when binary
```

## Environment

Python 3.10+ is recommended.

Install dependencies:

```powershell
cd C:\Users\admin\lecture\ai_agent\live_benchmark_climate
python -m pip install -r requirements.txt
```

If you use conda:

```powershell
cd C:\Users\admin\lecture\ai_agent\live_benchmark_climate
conda activate base
python -m pip install -r requirements.txt
```

## Configuration

No private API key, private API URL, or personal email address is committed to the repository. Use environment variables or the frontend input boxes.

Copy the example environment file if you want local persistent configuration:

```powershell
copy .env.example .env
```

Edit `.env` locally. Do not commit it.

Key variables:

```text
METEOAGENT_LLM_ENDPOINT=https://your-openai-compatible-endpoint/v1/chat/completions
METEOAGENT_MODEL_NAME=your-model-name
METEOAGENT_LLM_API_KEY=
OPENAI_API_KEY=
OPENALEX_API_KEY=
METEOAGENT_CROSSREF_MAILTO=your-email@example.com
SEMANTIC_SCHOLAR_API_KEY=
METEOAGENT_TRUST_ENV_PROXY=0
```

Notes:

- `METEOAGENT_LLM_ENDPOINT` should point to an OpenAI-compatible Chat Completions endpoint.
- `METEOAGENT_LLM_API_KEY` or `OPENAI_API_KEY` is used only when no token is provided from the frontend.
- `METEOAGENT_CROSSREF_MAILTO` is recommended for polite Crossref API usage.
- Keep `Use env proxy` disabled unless your system proxy variables are known to be correct.

## Start the Web App

Start the server in the background:

```powershell
cd C:\Users\admin\lecture\ai_agent\live_benchmark_climate
python scripts\start_server.py
```

Open:

```text
http://127.0.0.1:8000
```

The frontend provides two URL-level language variants:

```text
English UI: http://127.0.0.1:8000/?lang=en
Chinese UI: http://127.0.0.1:8000/?lang=zh
```

The root URL defaults to the English UI. Use the Chinese URL when recording or presenting in Chinese.

Stop the server:

```powershell
python scripts\stop_server.py
```

Run the server in the foreground when you want logs in the terminal:

```powershell
python scripts\run_server.py
```

Health check:

```powershell
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/health').read().decode())"
```

## Frontend Demo Flow

1. Open `http://127.0.0.1:8000/?lang=en` for English, or `http://127.0.0.1:8000/?lang=zh` for Chinese.
2. Enter a meteorological research task, for example:

```text
I want to do station-to-grid precipitation assimilation over North China and generate Python code and charts.
```

3. If the network is unstable, disable `DeepResearch` first and demonstrate the local workflow.
4. If you have an LLM token, enter it in the `LLM token` input box. Otherwise, disable `LLM` and the workflow will use rule-based fallback summaries.
5. Click `Run workflow`.
6. Watch the left trace update step by step.
7. Click a completed agent step to inspect its summary and full JSON output.
8. Use `Ask this step` to open a sub-session question that does not affect the running main workflow.
9. Use `Interrupt and rerun from here` to preserve upstream trace and regenerate the downstream workflow from the selected completed agent.

Example correction for `DatasetSearchAgent`:

```text
Do not prioritize ERA5 here. Prefer Chinese station observations and CMADaaS first; use ERA5 only as a fallback background field.
```

The current implementation uses a stable soft-interrupt design: the frontend aborts the current stream, the backend tracks the active `revision_id`, and late events from old revisions do not overwrite the latest result.

## Run One Workflow from the Command Line

Fast local run without LLM and without online literature research:

```powershell
python scripts\run_workflow.py "I want to do station-to-grid precipitation assimilation over North China and generate Python code and charts" --no-llm --no-research
```

Run with DeepResearch but without LLM summary:

```powershell
python scripts\run_workflow.py "I want to do station-to-grid precipitation assimilation over North China and generate Python code and charts" --no-llm
```

Run with LLM and DeepResearch:

```powershell
python scripts\run_workflow.py "I want to compare CMIP6 multi-model precipitation datasets for regional evaluation" `
  --llm-token "your-token" `
  --openalex-api-key "your-openalex-key" `
  --crossref-mailto "your-email@example.com" `
  --semantic-scholar-api-key "optional-semantic-scholar-key"
```

Default outputs:

```text
outputs/workflow_result.json
outputs/forum_analysis.json
outputs/assimilated_field.png
outputs/research_results.json
```

Frontend runs write revision-specific outputs to:

```text
outputs/runs/<run_id>/<revision_id>/
```

## Build the QA Benchmark

Build a QA benchmark from public forum pages:

```powershell
python scripts\build_qa_benchmark.py --max-pages 5 --max-threads 30 --out data\qxhome_qa_benchmark.jsonl
```

Run forum-topic analysis:

```powershell
python scripts\analyze_forum.py --input data\qxhome_qa_benchmark.jsonl --out outputs\forum_analysis.json
```

If you have saved public HTML pages locally:

```powershell
python scripts\analyze_forum.py --html-dir data\raw_html --out outputs\forum_analysis.json
python scripts\build_qa_benchmark.py --html-dir data\raw_html --out data\qxhome_qa_benchmark.jsonl
```

The benchmark records use:

- `query`: forum title plus question body.
- `answer`: merged high-quality replies.
- `answer_steps`: extracted step-by-step solution fragments when available.

## Evaluation

Fast 100-case evaluation without online DeepResearch:

```powershell
python scripts\evaluate_benchmark.py --benchmark data\qxhome_qa_benchmark.jsonl --limit 100 --out-dir outputs\evaluation_fast
```

Small online evaluation with DeepResearch:

```powershell
python scripts\evaluate_benchmark.py --benchmark data\qxhome_qa_benchmark.jsonl --limit 5 --enable-research --out-dir outputs\evaluation_research
```

Evaluation outputs:

```text
outputs/evaluation_fast/evaluation_summary.json
outputs/evaluation_fast/evaluation_cases.json
outputs/evaluation_fast/evaluation_cases.csv
```

Metrics include:

- `keyword_recall`: keyword overlap between benchmark answer and final report plus trace.
- `routing_completion_rate`: whether the agents planned by Decomposer completed.
- `agent_invocation_rate`: which agents were dynamically invoked.
- `latency_seconds`: per-case runtime.
- `process_errors`: non-blocking errors such as API rate limits or download failures.

## Human-in-the-loop Runtime

The current runtime is built around lightweight checkpoint/revision concepts:

- `run_id`: one user workflow run.
- `revision_id`: one correction branch of the run.
- `step_id`: one agent execution step.
- `status`: `running`, `done`, `error`, or `superseded`.
- `preserved_traces`: upstream steps kept when rerunning from a selected agent.
- `correction_instruction`: the human correction injected into downstream rerun.

This makes the current soft-interrupt design easy to upgrade later into hard cancellation by adding cancellation tokens to LLM calls, web requests, and code execution.

## FastAPI Endpoints

```text
GET  /api/health
POST /api/workflows
POST /api/workflows/stream
GET  /api/workflows/latest
POST /api/agent-step/ask
GET  /api/artifacts/{artifact_path}
```

`/api/workflows/stream` returns newline-delimited JSON events:

```text
workflow_start
agent_start
agent_progress
agent_done
workflow_done
workflow_error
```

Correction replay payload example:

```json
{
  "run_id": "run-...",
  "revision_id": "rev-2",
  "restart_from_agent": "DatasetSearchAgent",
  "correction_instruction": "Prefer station observations and CMADaaS first.",
  "preserved_traces": []
}
```

## Security and Repository Hygiene

- Do not commit `.env`.
- Do not commit `outputs/`.
- Do not commit runtime logs.
- Do not hard-code private LLM endpoints, API keys, or personal email addresses.
- Use `.env.example` as the public template.
- Binary deliverables may contain personal metadata, so they are ignored by default.

## Troubleshooting

### The frontend still shows old behavior

Restart the server:

```powershell
python scripts\stop_server.py
python scripts\start_server.py
```

Then hard-refresh the browser. If the browser shortcut is occupied, open:

```text
http://127.0.0.1:8000/?v=2
```

### LLM connection fails

Check:

- `METEOAGENT_LLM_ENDPOINT`
- `METEOAGENT_MODEL_NAME`
- `METEOAGENT_LLM_API_KEY` or frontend token
- `Use env proxy` should usually stay off

### DeepResearch is slow or partially fails

This is expected when external literature APIs are slow or rate-limited. Errors are recorded in trace and the Papers panel, while the rest of the workflow continues.

### Chart artifacts do not load

Rerun the workflow. Artifact URLs are served by:

```text
/api/artifacts/...
```

## Deliverables

Generated report and presentation files are kept under `deliverables/`, but binary artifacts are ignored by default for public repository hygiene.

For live demos, use:

```text
http://127.0.0.1:8000
```
