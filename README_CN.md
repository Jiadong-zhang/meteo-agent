# MeteoAgent

MeteoAgent 是一个面向气象领域研究生的自动化数据发现、文献调研、数据处理与过程可视化 agent 原型。它的目标不是只给一段泛泛回答，而是把“我想做降尺度/预报订正/站点转栅格同化/多模式数据选择”等自然语言需求，拆解成可执行的科研工作流：先理解任务，再查文献，再找数据源，再给处理方案、代码、指标和图表。

当前项目已经包含 Python 多 agent 工作流、FastAPI 后端、Elicit 风格三栏前端、气象家园 QA benchmark、DeepResearch 文献 API 调用、DatasetSearch 数据源推荐与搜索、CodeAgent 同化示例，以及 trace 插话/纠偏重跑功能。

## 功能概览

- DecomposerAgent：每次输入新 query 后重新识别任务类型、变量、区域、时间尺度、目标输出，并生成 agent run_order 与 routing_graph。
- ForumAnalysisAgent：读取气象家园公开 QA benchmark，提取真实用户常见痛点，例如数据下载、代码作图、同化/插值、极值统计、Gamma/偏态处理。
- DeepResearchAgent：生成文献检索 query，调用 OpenAlex、arXiv、Crossref、Semantic Scholar，筛选主题相关论文，抽取 input/output/data/method，并总结跨论文共性规律。
- DatasetSearchAgent：结合论文线索和本地数据目录，推荐 ERA5、GFS、NOAA、NASA POWER、CMADaaS/CMA 等数据源，并给出可下载入口或人工获取网站。
- ProcessingPlannerAgent：生成气象数据处理方案，包括变量/单位检查、站点质控、站点转栅格、同化/订正、Gamma/偏态诊断和评估指标。
- CodeAgent：运行轻量 demo，完成 IDW station-to-grid + nudging analysis，输出 RMSE 指标、Python 代码和图表。
- ReportAgent：汇总 trace、文献、数据源、处理方案、代码和图表，形成前端报告。
- 前端交互：左侧 trace、中间报告、右侧数据源/文献/代码/图表；左右列可拖拽调宽。
- Human-in-the-loop：点击已完成 agent，可对该 step 插话提问；也可从该 step 输入纠偏意见并重跑后续流程。

## 项目结构

```text
live_benchmark_climate/
  meteo_agent/
    app.py              FastAPI API、流式 workflow、step 问答、纠偏重跑
    workflow.py         多 agent 编排、run/revision/step 状态、报告生成
    decomposer.py       任务识别、任务分解、agent 路由
    research.py         DeepResearch 文献检索、筛选、PDF/摘要信息抽取
    dataset_search.py   数据源验证、联网搜索、不可直接下载数据源记录
    datasets.py         本地数据源目录匹配与处理方案推荐
    assimilation.py     站点转栅格、nudging 同化、指标与图表
    forum.py            气象家园公开页面爬取、论坛分析、QA benchmark 构造
    evaluation.py       benchmark 效果评估与过程评估
  web/
    index.html          三栏前端页面
    app.js              流式渲染、trace 点击、插话、纠偏重跑
    styles.css          前端布局与组件样式
  scripts/
    start_server.py     后台启动 FastAPI + 前端
    stop_server.py      停止后台服务
    run_server.py       前台运行服务
    run_workflow.py     命令行运行单条 workflow
    crawl_qxhome.py     爬取公开论坛页面
    build_qa_benchmark.py 构建 QA benchmark
    evaluate_benchmark.py 运行 benchmark 评估
  data/
    qxhome_qa_benchmark.jsonl  当前 100 条 QA benchmark
    sample_forum_posts.jsonl   示例论坛数据
  configs/
    dataset_catalog.json       数据源目录
  outputs/
    runs/                      每次 run/revision 的输出
    workflow_result.json       最近一次 workflow 结果
  deliverables/
    MeteoAgent_实验报告.docx
    MeteoAgent_汇报PPT.pptx
```

## 运行环境

推荐使用 Python 3.10+。项目不需要 .NET，也不再通过 .NET `ProcessStartInfo` 启动 Python，前后端统一由 FastAPI 服务承载。

安装依赖：

```powershell
cd C:\Users\admin\lecture\ai_agent\live_benchmark_climate
python -m pip install -r requirements.txt
```

如果你使用 conda：

```powershell
cd C:\Users\admin\lecture\ai_agent\live_benchmark_climate
conda activate base
python -m pip install -r requirements.txt
```

## 启动前端和后端

后台启动服务：

```powershell
cd C:\Users\admin\lecture\ai_agent\live_benchmark_climate
python scripts\start_server.py
```

启动成功后访问：

```text
http://127.0.0.1:8000
```

前端支持通过 URL 直接进入中英文两个版本：

```text
英文界面：http://127.0.0.1:8000/?lang=en
中文界面：http://127.0.0.1:8000/?lang=zh
```

默认根地址会打开英文界面；中文汇报或录屏时建议直接使用 `?lang=zh`。

停止服务：

```powershell
python scripts\stop_server.py
```

前台运行服务，适合查看日志：

```powershell
python scripts\run_server.py
```

健康检查：

```powershell
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/health').read().decode())"
```

## 前端演示流程

1. 打开 `http://127.0.0.1:8000/?lang=zh` 使用中文界面；也可以打开 `http://127.0.0.1:8000/?lang=en` 使用英文界面。
2. 在中间输入框输入气象任务，例如：

```text
我想做华北降水站点转栅格同化，并生成 Python 代码和图。
```

3. 如果现场网络不稳定，可以取消勾选 `DeepResearch`，先演示 Decomposer、DatasetSearch、ProcessingPlanner、CodeAgent 和前端 trace。
4. 如果有 LLM token，在 `LLM token` 输入框填入 token，并保持 `LLM` 勾选；否则取消 `LLM`，系统会使用规则版报告。
5. 点击 `Run workflow`。
6. 左侧 trace 会逐步显示各 agent；中间报告会先显示 Decomposer 的任务分解和路由，再逐步展示最终报告；右侧展示 Datasets、Papers、Code、Charts。
7. 点击左侧任意已完成 agent，可以查看该 agent 的摘要和完整 JSON 输出。
8. 在 trace 详情中使用 `插话提问`，例如问：

```text
这一步为什么推荐 ERA5，也推荐 CMADaaS？
```

该 sub-session 只解释当前 step，不会影响正在运行的主流程。

9. 在 trace 详情中使用 `打断并从这里重跑`，例如对 DatasetSearchAgent 输入：

```text
这里不要优先 ERA5，改成优先中国站点数据和 CMADaaS；如果没有权限，再把 ERA5 作为替代背景场。
```

系统会保留该 agent 之前的 trace，从被点击的 agent 开始重新生成后续流程。当前实现是软中断：前端 abort 当前流，后端用 run_id/revision_id 避免旧 revision 的迟到结果覆盖最新结果。

## 命令行运行单条 workflow

快速无联网、无 LLM 运行：

```powershell
python scripts\run_workflow.py "我想做华北降水站点转栅格同化，并生成 Python 代码和图" --no-llm --no-research
```

启用 DeepResearch，但不使用 LLM 总结：

```powershell
python scripts\run_workflow.py "我想做华北降水站点转栅格同化，并生成 Python 代码和图" --no-llm
```

启用 LLM 和 DeepResearch：

```powershell
python scripts\run_workflow.py "我想做华北降水站点转栅格同化，并生成 Python 代码和图" --llm-token "你的 token"
```

指定文献 API 配置：

```powershell
python scripts\run_workflow.py "我想比较 CMIP6 多模式降水数据并做区域评估" `
  --llm-token "你的 token" `
  --openalex-api-key "你的 OpenAlex key" `
  --crossref-mailto "your-email@example.com" `
  --semantic-scholar-api-key "可选 Semantic Scholar key"
```

输出默认写入：

```text
outputs/workflow_result.json
outputs/forum_analysis.json
outputs/assimilated_field.png
outputs/research_results.json
```

通过前端运行时，每个 run/revision 会写入：

```text
outputs/runs/<run_id>/<revision_id>/
```

## LLM 与 API 配置

项目中的 LLM 调用统一使用 OpenAI-compatible Chat Completions：

```text
Endpoint: 通过环境变量 `METEOAGENT_LLM_ENDPOINT` 配置
Model: 通过环境变量 `METEOAGENT_MODEL_NAME` 配置
```

注意：为了避免把私有 API URL 写入代码，使用 LLM 前需要先设置 `METEOAGENT_LLM_ENDPOINT` 和 `METEOAGENT_MODEL_NAME`。token 有两种方式：

```powershell
# 方式 1：前端输入框临时输入，推荐用于演示

# 方式 2：设置环境变量作为本机 fallback
$env:METEOAGENT_LLM_ENDPOINT="https://your-openai-compatible-endpoint/v1/chat/completions"
$env:METEOAGENT_MODEL_NAME="your-model-name"
$env:METEOAGENT_LLM_API_KEY="你的 token"
python scripts\start_server.py
```

文献 API：

- OpenAlex：可在前端输入 OpenAlex API key，也可命令行传 `--openalex-api-key`。
- arXiv：不需要 key。
- Crossref：建议提供 polite email，可在前端或环境变量 `METEOAGENT_CROSSREF_MAILTO` 中设置。
- Semantic Scholar：可不填；无 key 时可能被限流。

代理设置：

- 默认不使用系统代理，避免请求被错误转到 `127.0.0.1:9`。
- 如果你确定系统代理可用，可以在前端勾选 `Use env proxy`，或命令行添加 `--trust-env-proxy`。

## 构建气象家园 QA Benchmark

爬取公开页面并构建 QA benchmark：

```powershell
python scripts\build_qa_benchmark.py --max-pages 5 --max-threads 30 --out data\qxhome_qa_benchmark.jsonl
```

只做论坛问题画像分析：

```powershell
python scripts\analyze_forum.py --input data\qxhome_qa_benchmark.jsonl --out outputs\forum_analysis.json
```

如果现场网络不稳定，可以把公开页面另存为 HTML 放到 `data/raw_html/`，再离线处理：

```powershell
python scripts\analyze_forum.py --html-dir data\raw_html --out outputs\forum_analysis.json
python scripts\build_qa_benchmark.py --html-dir data\raw_html --out data\qxhome_qa_benchmark.jsonl
```

当前仓库中已经包含：

```text
data/qxhome_qa_benchmark.jsonl
```

其中 query 是论坛问题标题和正文，answer 合并最终回答和可解析的逐步解答，answer_steps 保存可识别的步骤化回答。

## 运行评估

快速评估 100 条 benchmark，不启用联网 DeepResearch：

```powershell
python scripts\evaluate_benchmark.py --benchmark data\qxhome_qa_benchmark.jsonl --limit 100 --out-dir outputs\evaluation_fast
```

小规模联网评估，启用 DeepResearch：

```powershell
python scripts\evaluate_benchmark.py --benchmark data\qxhome_qa_benchmark.jsonl --limit 5 --enable-research --out-dir outputs\evaluation_research
```

评估输出：

```text
outputs/evaluation_fast/evaluation_summary.json
outputs/evaluation_fast/evaluation_cases.json
outputs/evaluation_fast/evaluation_cases.csv
```

评估指标包括：

- keyword_recall：最终报告和 trace 对 benchmark answer 关键词的覆盖。
- routing_completion_rate：Decomposer 规划的 expected_agents 是否完成。
- agent_invocation_rate：不同 agent 的实际调用比例。
- latency_seconds：单条样本运行耗时。
- process_errors：文献 API 限流、下载失败等非阻塞错误。

## Human-in-the-loop 设计

当前实现的是适合现场展示的软中断版本：

- 每次运行有 `run_id`。
- 每次纠偏有 `revision_id`。
- 每个 agent step 有 `step_id`、`status`、`revision_id`。
- 用户可以点击已完成 agent 提问，形成只读 sub-session。
- 用户可以从已完成 agent 输入纠偏意见并重跑后续。
- 前端会 abort 当前流，后端记录 active revision，旧 revision 即使晚结束也不会覆盖最新结果。

这个设计可以自然升级为真正的硬中断：在当前基础上给 LLM 请求、联网搜索和代码执行加入 cancellation token 即可，不需要重写架构。

## FastAPI 接口

主要接口：

```text
GET  /api/health
POST /api/workflows
POST /api/workflows/stream
GET  /api/workflows/latest
POST /api/agent-step/ask
GET  /api/artifacts/{artifact_path}
```

`/api/workflows/stream` 使用 NDJSON 流式返回事件：

```text
workflow_start
agent_start
agent_progress
agent_done
workflow_done
workflow_error
```

纠偏重跑时，前端会向 `/api/workflows/stream` 传：

```json
{
  "run_id": "run-...",
  "revision_id": "rev-2",
  "restart_from_agent": "DatasetSearchAgent",
  "correction_instruction": "优先中国站点数据和 CMADaaS",
  "preserved_traces": []
}
```

## 常见问题

### 前端还是旧行为

浏览器可能缓存了 `app.js`。可以尝试：

```powershell
python scripts\stop_server.py
python scripts\start_server.py
```

然后在浏览器打开开发者工具，右键刷新按钮选择硬性重新加载。Edge 上如果 `Ctrl+F5` 被亮度快捷键占用，可以在地址栏后加一个临时参数：

```text
http://127.0.0.1:8000/?v=2
```

### LLM 连接报 127.0.0.1:9 代理错误

不要勾选 `Use env proxy`。该选项表示让 requests 读取系统环境变量中的代理配置；如果系统代理配置错误，请保持关闭。

### DeepResearch 很慢或部分 API 失败

这是正常的联网不稳定问题。系统会把错误写入 trace 和 Papers 面板，同时继续执行 DatasetSearch、ProcessingPlanner、CodeAgent 和 ReportAgent。现场展示时可以先关闭 `DeepResearch`。

### 图表打不开

图表路径由 `/api/artifacts/...` 提供。如果旧输出路径变化，重新运行一次 workflow 即可。

## 交付物

实验报告和汇报 PPT 位于：

```text
deliverables/MeteoAgent_实验报告.docx
deliverables/MeteoAgent_汇报PPT.pptx
```

前端现场展示建议使用：

```text
http://127.0.0.1:8000
```
