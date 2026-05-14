const urlLanguage = new URLSearchParams(window.location.search).get("lang");
const initialLanguage = urlLanguage === "zh" ? "zh" : "en";

const state = {
  latest: null,
  autoFollow: false,
  selectedTraceIndex: null,
  tracePinned: false,
  activeController: null,
  activeStreamId: 0,
  revisionCounter: 1,
  stepAnswers: {},
  stepQuestions: {},
  stepCorrections: {},
  lang: initialLanguage,
};

const els = {
  brandSubtitle: document.getElementById("brandSubtitle"),
  healthStatus: document.getElementById("healthStatus"),
  traceTitle: document.getElementById("traceTitle"),
  queryForm: document.getElementById("queryForm"),
  queryInput: document.getElementById("queryInput"),
  tokenInput: document.getElementById("tokenInput"),
  openalexKeyInput: document.getElementById("openalexKeyInput"),
  crossrefMailtoInput: document.getElementById("crossrefMailtoInput"),
  semanticScholarKeyInput: document.getElementById("semanticScholarKeyInput"),
  useLlm: document.getElementById("useLlm"),
  enableResearch: document.getElementById("enableResearch"),
  trustEnvProxy: document.getElementById("trustEnvProxy"),
  runButton: document.getElementById("runButton"),
  loadLatest: document.getElementById("loadLatest"),
  langEnLink: document.getElementById("langEnLink"),
  langZhLink: document.getElementById("langZhLink"),
  llmLabel: document.getElementById("llmLabel"),
  researchLabel: document.getElementById("researchLabel"),
  proxyLabel: document.getElementById("proxyLabel"),
  traceList: document.getElementById("traceList"),
  traceDetail: document.getElementById("traceDetail"),
  report: document.getElementById("report"),
  datasetsPanel: document.getElementById("datasetsPanel"),
  papersPanel: document.getElementById("papersPanel"),
  codePanel: document.getElementById("codePanel"),
  chartsPanel: document.getElementById("chartsPanel"),
};

const translations = {
  en: {
    brandSubtitle: "Meteorological data discovery and processing workflow",
    loadLatestTitle: "Load latest run",
    resizeTrace: "Resize Trace column",
    resizeEvidence: "Resize evidence panel",
    traceTitle: "Trace",
    traceEmpty: "Click an agent to inspect its output.",
    querySample: "I want to do station-to-grid precipitation assimilation over North China and generate Python code and charts.",
    tokenPlaceholder: "LLM token, used only for this request",
    openalexPlaceholder: "OpenAlex API key, optional",
    crossrefPlaceholder: "Crossref polite email, e.g. researcher@example.com",
    semanticPlaceholder: "Semantic Scholar API key, optional",
    useProxy: "Use env proxy",
    runWorkflow: "Run workflow",
    running: "Running",
    rerunning: "Re-running",
    readyTitle: "Ready",
    readyText: "Enter a meteorological research task and run the workflow.",
    fullOutputJson: "Full output JSON",
    askThisStep: "Ask this step",
    askPlaceholder: "For example: why did this step choose this dataset, and how will its output be used downstream?",
    askButton: "Ask",
    askEmpty: "This sub-session explains only the selected step and does not affect the running workflow.",
    askMissing: "Enter a question about this step first.",
    askRunning: "Answering from this step trace...",
    correctFromStep: "Correct and rerun from this step",
    correctPlaceholder: "For example: do not prioritize ERA5 here; prefer station observations and CMADaaS first, then use ERA5 as fallback.",
    correctButton: "Interrupt and rerun from here",
    correctHintReady: "The workflow will preserve upstream trace and rerun from this agent.",
    correctHintDisabled: "Only completed or failed agents can be used as correction checkpoints.",
    taskDecomposition: "Task Decomposition and Routing",
    analyzingTask: "Analyzing this specific question",
    decomposerRunning: "Identifying task type, variables, region, temporal scale, and routing to suitable agents.",
    taskType: "Task type",
    researchIntent: "Research intents",
    variables: "Variables",
    regionTime: "Region / time",
    targetOutputs: "Target outputs",
    methodHints: "Processing hints",
    routeOrder: "Route order",
    input: "Input",
    output: "Output",
    unspecifiedRegion: "unspecified region",
    unspecifiedTime: "unspecified time",
    unidentified: "unidentified",
    noDatasets: "No datasets yet.",
    noPapers: "No papers yet.",
    chartPending: "Chart will appear after CodeAgent finishes.",
    codeRunning: "CodeAgent is running the processing demo.",
    datasetRunning: "DatasetSearch is validating dataset hints and searching sources.",
    deepResearchRunning: "DeepResearch is running.",
    deepResearchNotRun: "DeepResearch has not run, or literature APIs are not reachable.",
    noReport: "No report yet.",
    humanCorrection: "Human correction",
  },
  zh: {
    brandSubtitle: "气象数据发现与处理工作流",
    loadLatestTitle: "加载最近一次运行",
    resizeTrace: "拖拽调整 Trace 宽度",
    resizeEvidence: "拖拽调整右侧面板宽度",
    traceTitle: "Trace",
    traceEmpty: "点击一个 agent 查看完整输出。",
    querySample: "我想做华北降水站点转栅格同化，并生成 Python 代码和图。",
    tokenPlaceholder: "LLM token，只用于本次请求，不保存",
    openalexPlaceholder: "OpenAlex API key，可选，只用于本次请求",
    crossrefPlaceholder: "Crossref polite email，例如 researcher@example.com",
    semanticPlaceholder: "Semantic Scholar API key，可选",
    useProxy: "使用环境代理",
    runWorkflow: "运行工作流",
    running: "运行中",
    rerunning: "重新运行中",
    readyTitle: "就绪",
    readyText: "输入气象研究任务后运行工作流。",
    fullOutputJson: "完整输出 JSON",
    askThisStep: "问这一步",
    askPlaceholder: "例如：这一步为什么这么选数据？它的输出会怎么传给后续？",
    askButton: "插话提问",
    askEmpty: "这个 sub-session 只解释当前 step，不会影响正在运行的主流程。",
    askMissing: "先输入你想问这一步的问题。",
    askRunning: "正在基于这个 step 的 trace 回答...",
    correctFromStep: "从这一步纠偏重跑",
    correctPlaceholder: "例如：这里不要优先 ERA5，改成优先中国站点数据和 CMADaaS；如果没有权限再给 ERA5 作为替代。",
    correctButton: "打断并从这里重跑",
    correctHintReady: "会保留这个 agent 之前的 trace，并从当前 agent 开始重新生成后续。",
    correctHintDisabled: "只有已经完成或失败的 agent 可以作为纠偏起点。",
    taskDecomposition: "任务分解与路由",
    analyzingTask: "正在分析这个具体问题",
    decomposerRunning: "正在识别任务类型、变量、区域、时间尺度，并准备路由到合适的 agent。",
    taskType: "任务类型",
    researchIntent: "研究意图",
    variables: "变量",
    regionTime: "区域 / 时段",
    targetOutputs: "目标输出",
    methodHints: "处理方法线索",
    routeOrder: "路由顺序",
    input: "输入",
    output: "输出",
    unspecifiedRegion: "未指定区域",
    unspecifiedTime: "未指定时段",
    unidentified: "未识别",
    noDatasets: "暂无数据源。",
    noPapers: "暂无文献。",
    chartPending: "CodeAgent 完成后会显示图表。",
    codeRunning: "CodeAgent 正在运行处理示例。",
    datasetRunning: "DatasetSearch 正在验证数据线索和检索数据源。",
    deepResearchRunning: "DeepResearch 正在运行。",
    deepResearchNotRun: "DeepResearch 未运行，或当前网络无法访问文献 API。",
    noReport: "暂无报告。",
    humanCorrection: "人工纠偏",
  },
};

function t(key) {
  return translations[state.lang]?.[key] || translations.en[key] || key;
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function setText(element, value) {
  if (element) element.textContent = value;
}

function setPlaceholder(element, value) {
  if (element) element.setAttribute("placeholder", value);
}

function applyLanguage() {
  document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
  els.langEnLink?.classList.toggle("active", state.lang === "en");
  els.langZhLink?.classList.toggle("active", state.lang === "zh");
  setText(els.brandSubtitle, t("brandSubtitle"));
  setText(els.traceTitle, t("traceTitle"));
  setText(els.proxyLabel, t("useProxy"));
  setText(els.runButton, t("runWorkflow"));
  if (els.loadLatest) els.loadLatest.title = t("loadLatestTitle");
  document.querySelector('[data-resizer="trace"]')?.setAttribute("title", t("resizeTrace"));
  document.querySelector('[data-resizer="evidence"]')?.setAttribute("title", t("resizeEvidence"));
  setPlaceholder(els.tokenInput, t("tokenPlaceholder"));
  setPlaceholder(els.openalexKeyInput, t("openalexPlaceholder"));
  setPlaceholder(els.crossrefMailtoInput, t("crossrefPlaceholder"));
  setPlaceholder(els.semanticScholarKeyInput, t("semanticPlaceholder"));
  if (!state.latest) {
    els.queryInput.value = t("querySample");
    els.report.innerHTML = `<h2>${escapeHtml(t("readyTitle"))}</h2><p>${escapeHtml(t("readyText"))}</p>`;
    els.traceDetail.innerHTML = `<p class="empty">${escapeHtml(t("traceEmpty"))}</p>`;
  }
}

function setColumnWidth(name, value) {
  const key = name === "trace" ? "--trace-width" : "--evidence-width";
  const min = name === "trace" ? 220 : 300;
  const max = name === "trace" ? 560 : 680;
  const width = clamp(Math.round(value), min, max);
  document.documentElement.style.setProperty(key, `${width}px`);
  localStorage.setItem(`meteoagent:${key}`, `${width}px`);
}

function initColumnResizers() {
  ["--trace-width", "--evidence-width"].forEach((key) => {
    const saved = localStorage.getItem(`meteoagent:${key}`);
    if (saved) document.documentElement.style.setProperty(key, saved);
  });

  document.querySelectorAll(".column-resizer").forEach((handle) => {
    handle.addEventListener("pointerdown", (event) => {
      event.preventDefault();
      const kind = handle.dataset.resizer;
      const workspace = document.querySelector(".workspace");
      if (!workspace || !kind) return;
      handle.classList.add("dragging");
      handle.setPointerCapture(event.pointerId);

      const onMove = (moveEvent) => {
        const rect = workspace.getBoundingClientRect();
        if (kind === "trace") {
          setColumnWidth("trace", moveEvent.clientX - rect.left);
        } else {
          setColumnWidth("evidence", rect.right - moveEvent.clientX);
        }
      };

      const onUp = () => {
        handle.classList.remove("dragging");
        handle.removeEventListener("pointermove", onMove);
        handle.removeEventListener("pointerup", onUp);
        handle.removeEventListener("pointercancel", onUp);
      };

      handle.addEventListener("pointermove", onMove);
      handle.addEventListener("pointerup", onUp);
      handle.addEventListener("pointercancel", onUp);
    });
  });
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function toArray(value) {
  if (Array.isArray(value)) return value;
  if (value === undefined || value === null || value === "") return [];
  if (typeof value === "object") return Object.values(value);
  return [value];
}

function joinText(value, separator = ", ", fallback = "") {
  const items = toArray(value)
    .map((item) => {
      if (item === undefined || item === null) return "";
      if (typeof item === "object") return JSON.stringify(item);
      return String(item);
    })
    .filter(Boolean);
  return items.length ? items.join(separator) : fallback;
}

function shortOutput(output) {
  if (Array.isArray(output)) {
    return `${output.length} items`;
  }
  if (output && typeof output === "object") {
    if (output.message) return output.message;
    if (output.task_type) return output.task_type;
    if (output.method) return output.method;
    if (output.queries) return `${toArray(output.queries).length} queries`;
    if (output.screening) return "screening papers";
    if (typeof output.used_llm === "boolean") return output.used_llm ? "LLM summary" : "rule summary";
    return Object.keys(output).slice(0, 4).join(", ");
  }
  return String(output ?? "");
}

function markdownLite(text) {
  const lines = String(text ?? "").split(/\r?\n/);
  let html = "";
  let inList = false;
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
      continue;
    }
    if (trimmed.startsWith("- ")) {
      if (!inList) {
        html += "<ul>";
        inList = true;
      }
      html += `<li>${escapeHtml(trimmed.slice(2))}</li>`;
    } else {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
      if (trimmed.endsWith("：") || trimmed.endsWith(":")) {
        html += `<h2>${escapeHtml(trimmed.replace(/[：:]$/, ""))}</h2>`;
      } else {
        html += `<p>${escapeHtml(trimmed)}</p>`;
      }
    }
  }
  if (inList) html += "</ul>";
  return html;
}

function findTrace(data, agent) {
  return [...(data.traces || [])].reverse().find((trace) => trace.agent === agent);
}

function traceStatus(trace) {
  if (trace?.superseded) return "superseded";
  if (trace?.status === "running") return "running";
  if (trace?.status === "error") return "error";
  if (trace?.output?.status === "running") return "running";
  if (trace?.output?.status === "error") return "error";
  return "done";
}

function traceKey(trace, index = 0) {
  return trace?.step_id || `${trace?.revision_id || "rev"}:${trace?.agent || "agent"}:${index}`;
}

function compactJson(value) {
  return JSON.stringify(value ?? {}, null, 2);
}

function traceSummary(trace) {
  const output = trace?.output;
  if (!output || typeof output !== "object") return escapeHtml(String(output ?? ""));
  if (trace.agent === "DecomposerAgent") {
    const tasks = toArray(output.agent_tasks || output.tasks);
    const order = output.run_order || output.required_agents || [];
    return `
      <div class="detail-summary">
        <p><strong>Task type</strong> ${escapeHtml(output.task_type || "NA")}</p>
        <p><strong>Run order</strong> ${escapeHtml(joinText(order, " -> ", "NA"))}</p>
        ${tasks.length ? `<p><strong>Tasks</strong></p><ul>${tasks.map((task) => `<li>${escapeHtml(task.agent || "")}: ${escapeHtml(task.task || task.description || "")}</li>`).join("")}</ul>` : ""}
      </div>
    `;
  }
  if (trace.agent === "DeepResearchAgent") {
    const papers = toArray(output.papers || output.candidate_papers);
    const queries = output.queries || [];
    const screening = output.screening || {};
    return `
      <div class="detail-summary">
        <p><strong>Queries</strong> ${escapeHtml(joinText(queries, " | ", "NA"))}</p>
        <p><strong>Screening</strong> ${escapeHtml(JSON.stringify(screening))}</p>
        <p><strong>Papers shown</strong> ${escapeHtml(papers.length)}</p>
        ${papers.slice(0, 5).map((paper) => `<p>${escapeHtml(paper.title || "Untitled")}</p>`).join("")}
      </div>
    `;
  }
  if (trace.agent === "DatasetSearchAgent") {
    const local = toArray(output.local_recommendations);
    const hints = toArray(output.research_derived_dataset_hints);
    const web = toArray(output.web_dataset_results);
    return `
      <div class="detail-summary">
        <p><strong>Local recommendations</strong> ${escapeHtml(local.length)}</p>
        <p><strong>Research hints</strong> ${escapeHtml(hints.length)}</p>
        <p><strong>Web results</strong> ${escapeHtml(web.length)}</p>
        ${local.slice(0, 5).map((item) => `<p>${escapeHtml(item.name || item.dataset || "")}: ${escapeHtml(item.reason || item.judgement || "")}</p>`).join("")}
      </div>
    `;
  }
  if (trace.agent === "CodeAgent") {
    const metrics = output.metrics || {};
    const bg = metrics.background_vs_station || {};
    const analysis = metrics.analysis_vs_station || {};
    return `
      <div class="detail-summary">
        <p><strong>Method</strong> ${escapeHtml(output.method || "NA")}</p>
        <p><strong>Background RMSE</strong> ${escapeHtml(bg.rmse ?? "NA")}</p>
        <p><strong>Analysis RMSE</strong> ${escapeHtml(analysis.rmse ?? "NA")}</p>
      </div>
    `;
  }
  if (output.message) {
    return `<div class="detail-summary"><p>${escapeHtml(output.message)}</p></div>`;
  }
  return "";
}

const labelMap = {
  assimilation: "同化 / 站点转格点",
  downscaling: "降尺度",
  model_selection: "多模式数据选择",
  extreme_distribution: "极端值 / Gamma 偏态处理",
  bias_correction: "预报订正",
  general: "综合气象数据处理",
  literature_review: "文献调研",
  dataset_discovery: "数据发现",
  processing_plan: "处理方案",
  code_execution: "代码执行",
  precipitation: "降水",
  temperature: "气温",
  wind: "风场",
  humidity: "湿度",
  radiation: "辐射",
  "forecast product": "预报产品",
  "bias-corrected field": "订正后场",
  "gridded field": "栅格场",
  "figures/charts": "图表",
  "evaluation metrics": "评估指标",
};

const agentActionMap = {
  DecomposerAgent: "识别任务类型、研究意图、变量、区域、时间尺度，并生成后续 agent 路由。",
  ForumAnalysisAgent: "对照论坛 QA benchmark，补充真实用户常见痛点和任务约束。",
  DeepResearchAgent: "生成文献检索 query，筛选主题相关论文，抽取 input / output / data / method，并总结跨论文规律。",
  DatasetSearchAgent: "验证论文和任务中提到的数据源，联网搜索可下载入口、数据网站和人工获取路径。",
  ProcessingPlannerAgent: "把数据源和论文规律转成质控、插值、同化、偏态处理与评估指标方案。",
  CodeAgent: "运行或生成 Python demo，输出同化/处理指标、代码和图表。",
  ReportAgent: "汇总 trace、文献、数据源、处理建议、代码和图表，形成最终报告。",
};

function humanLabel(value) {
  const text = String(value ?? "").trim();
  if (!text) return "";
  return labelMap[text] || text.replaceAll("_", " ");
}

function joinLabels(value, separator = "、", fallback = "未识别") {
  const labels = toArray(value).map(humanLabel).filter(Boolean);
  return labels.length ? labels.join(separator) : fallback;
}

function renderTaskCard(task, index) {
  const agent = task.agent || `Agent ${index + 1}`;
  const action = agentActionMap[agent] || task.task || task.description || "执行该步骤的子任务。";
  const inputs = joinLabels(task.inputs, " / ", "上一步输出");
  const outputs = joinLabels(task.outputs, " / ", "下游可用结果");
  return `
    <li class="decomp-task">
      <div class="task-order">${escapeHtml(index + 1)}</div>
      <div>
        <h3>${escapeHtml(agent)}</h3>
        <p>${escapeHtml(action)}</p>
        <div class="task-meta">
          <span>输入：${escapeHtml(inputs)}</span>
          <span>输出：${escapeHtml(outputs)}</span>
        </div>
      </div>
    </li>
  `;
}

function renderDecompositionReport(data) {
  const trace = findTrace(data, "DecomposerAgent");
  if (!trace) return "";
  const output = trace.output || {};
  if (traceStatus(trace) === "running") {
    return `
      <section class="decomposition-report">
        <div class="report-eyebrow">Step 1 · DecomposerAgent</div>
        <h2>正在分析这个具体问题</h2>
        <p>${escapeHtml(output.message || "正在识别任务类型、变量、区域、时间尺度，并准备路由到合适的 agent。")}</p>
      </section>
    `;
  }
  if (!output || typeof output !== "object") return "";

  const requirements = output.query_requirements || {};
  const runOrder = toArray(output.run_order || output.required_agents);
  const tasks = toArray(output.agent_tasks || output.tasks).filter((task) => task && typeof task === "object");
  const downstreamTasks = tasks.filter((task) => task.agent !== "DecomposerAgent");
  const routingText = runOrder.length ? runOrder.join(" → ") : downstreamTasks.map((task) => task.agent).join(" → ");
  return `
    <section class="decomposition-report">
      <div class="report-eyebrow">Step 1 · DecomposerAgent</div>
      <h2>任务分解与路由</h2>
      <p class="decomp-query">针对当前问题：${escapeHtml(data.user_query || "")}</p>
      <div class="decomp-grid">
        <div>
          <span class="field-label">任务类型</span>
          <strong>${escapeHtml(humanLabel(output.task_type || requirements.task_type || "general"))}</strong>
        </div>
        <div>
          <span class="field-label">研究意图</span>
          <strong>${escapeHtml(joinLabels(requirements.intents))}</strong>
        </div>
        <div>
          <span class="field-label">变量</span>
          <strong>${escapeHtml(joinLabels(output.variables || requirements.variables))}</strong>
        </div>
        <div>
          <span class="field-label">区域 / 时段</span>
          <strong>${escapeHtml(`${joinLabels(requirements.regions, "、", "未指定区域")}；${joinLabels(requirements.temporal_scales, "、", "未指定时段")}`)}</strong>
        </div>
        <div>
          <span class="field-label">目标输出</span>
          <strong>${escapeHtml(joinLabels(requirements.target_outputs))}</strong>
        </div>
        <div>
          <span class="field-label">处理方法线索</span>
          <strong>${escapeHtml(joinLabels(requirements.methods))}</strong>
        </div>
      </div>
      <div class="routing-line">
        <span>路由顺序</span>
        <strong>${escapeHtml(routingText || "等待规划")}</strong>
      </div>
      ${downstreamTasks.length ? `<ol class="decomp-tasks">${downstreamTasks.map(renderTaskCard).join("")}</ol>` : ""}
    </section>
  `;
}

function renderProgressReport(data) {
  const running = (data.traces || []).find((trace) => traceStatus(trace) === "running");
  if (!running) return "";
  return `
    <section class="progress-report">
      <div class="report-eyebrow">Running</div>
      <h2>${escapeHtml(running.agent)}</h2>
      <p>${escapeHtml(running.output?.message || "Agent is running.")}</p>
    </section>
  `;
}

function renderTraceDetail(data) {
  const traces = data.traces || [];
  if (!traces.length) {
    els.traceDetail.innerHTML = '<p class="empty">点击一个 agent 查看完整输出。</p>';
    return;
  }
  const selectedIndex =
    state.selectedTraceIndex !== null && traces[state.selectedTraceIndex] ? state.selectedTraceIndex : traces.length - 1;
  const trace = traces[selectedIndex];
  state.selectedTraceIndex = selectedIndex;
  els.traceDetail.innerHTML = `
    <div class="detail-head">
      <h3>${escapeHtml(trace.agent)}</h3>
      <span class="trace-badge">${escapeHtml(traceStatus(trace))}</span>
    </div>
    <p class="detail-action">${escapeHtml(trace.action)}</p>
    ${traceSummary(trace)}
    <details class="raw-output">
      <summary>Full output JSON</summary>
      <pre><code>${escapeHtml(compactJson(trace.output))}</code></pre>
    </details>
  `;
}

function renderTrace(data) {
  const traces = data.traces || [];
  els.traceList.innerHTML = traces
    .map(
      (trace, index) => {
        const status = traceStatus(trace);
        const active = index === state.selectedTraceIndex ? "active" : "";
        return `
        <li class="trace-item ${status} ${active}">
          <button class="trace-button" type="button" data-index="${index}">
            <div class="trace-head">
              <div class="trace-agent">${index + 1}. ${escapeHtml(trace.agent)}</div>
              <span class="trace-badge">${status === "running" ? "running" : status === "error" ? "error" : "done"}</span>
            </div>
            <div class="trace-action">${escapeHtml(trace.action)}</div>
            <div class="trace-output">${escapeHtml(shortOutput(trace.output))}</div>
          </button>
        </li>
      `;
      }
    )
    .join("");
  els.traceList.querySelectorAll(".trace-button").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedTraceIndex = Number(button.dataset.index);
      state.tracePinned = true;
      renderTrace(state.latest || data);
      renderTraceDetail(state.latest || data);
    });
  });
}

function renderTraceDetail(data) {
  const traces = data.traces || [];
  if (!traces.length) {
    els.traceDetail.innerHTML = '<p class="empty">点击一个 agent 查看完整输出。</p>';
    return;
  }
  const selectedIndex =
    state.selectedTraceIndex !== null && traces[state.selectedTraceIndex] ? state.selectedTraceIndex : traces.length - 1;
  const trace = traces[selectedIndex];
  const status = traceStatus(trace);
  const key = traceKey(trace, selectedIndex);
  const answer = state.stepAnswers[key] || "";
  const questionDraft = state.stepQuestions[key] || "";
  const correctionDraft = state.stepCorrections[key] || "";
  const canCorrect = status === "done" || status === "error";
  state.selectedTraceIndex = selectedIndex;
  els.traceDetail.innerHTML = `
    <div class="detail-head">
      <h3>${escapeHtml(trace.agent)}</h3>
      <span class="trace-badge">${escapeHtml(status)}</span>
    </div>
    <p class="detail-action">${escapeHtml(trace.action)}</p>
    ${traceSummary(trace)}
    <div class="step-tools">
      <label class="step-label" for="stepQuestion">问这一步</label>
      <textarea id="stepQuestion" class="step-textarea" rows="3" placeholder="例如：这一步为什么这么选数据？它的输出会怎么传给后续？">${escapeHtml(questionDraft)}</textarea>
      <div class="step-actions">
        <button class="secondary-button" type="button" id="askStepButton">插话提问</button>
      </div>
      <div class="step-answer" id="stepAnswer">${answer ? markdownLite(answer) : '<p class="empty">这个 sub-session 只解释当前 step，不会影响正在运行的主流程。</p>'}</div>
    </div>
    <div class="step-tools correction-tools">
      <label class="step-label" for="correctionInstruction">从这一步纠偏重跑</label>
      <textarea id="correctionInstruction" class="step-textarea" rows="3" placeholder="例如：这里不要优先 ERA5，改成优先中国站点数据和 CMADaaS；如果没有权限再给 ERA5 作为替代。">${escapeHtml(correctionDraft)}</textarea>
      <div class="step-actions">
        <button class="danger-button" type="button" id="correctStepButton" ${canCorrect ? "" : "disabled"}>打断并从这里重跑</button>
      </div>
      ${canCorrect ? '<p class="step-hint">会保留这个 agent 之前的 trace，并从当前 agent 开始重新生成后续。</p>' : '<p class="step-hint">只有已经完成或失败的 agent 可以作为纠偏起点。</p>'}
    </div>
    <details class="raw-output">
      <summary>Full output JSON</summary>
      <pre><code>${escapeHtml(compactJson(trace.output))}</code></pre>
    </details>
  `;
  bindTraceDetailActions(data, trace, selectedIndex, key);
}

function renderTrace(data) {
  const traces = data.traces || [];
  els.traceList.innerHTML = traces
    .map((trace, index) => {
      const status = traceStatus(trace);
      const active = index === state.selectedTraceIndex ? "active" : "";
      const label = status === "running" ? "running" : status === "error" ? "error" : status === "superseded" ? "old" : "done";
      return `
        <li class="trace-item ${status} ${active}">
          <button class="trace-button" type="button" data-index="${index}">
            <div class="trace-head">
              <div class="trace-agent">${index + 1}. ${escapeHtml(trace.agent)}</div>
              <span class="trace-badge">${escapeHtml(label)}</span>
            </div>
            <div class="trace-action">${escapeHtml(trace.action)}</div>
            <div class="trace-output">${escapeHtml(shortOutput(trace.output))}</div>
          </button>
        </li>
      `;
    })
    .join("");
  els.traceList.querySelectorAll(".trace-button").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedTraceIndex = Number(button.dataset.index);
      state.tracePinned = true;
      renderTrace(state.latest || data);
      renderTraceDetail(state.latest || data);
    });
  });
}

function bindTraceDetailActions(data, trace, selectedIndex, key) {
  const askButton = document.getElementById("askStepButton");
  const correctButton = document.getElementById("correctStepButton");
  const questionInput = document.getElementById("stepQuestion");
  const answerBox = document.getElementById("stepAnswer");
  const correctionInput = document.getElementById("correctionInstruction");

  questionInput?.addEventListener("input", () => {
    state.stepQuestions[key] = questionInput.value;
  });
  correctionInput?.addEventListener("input", () => {
    state.stepCorrections[key] = correctionInput.value;
  });

  askButton?.addEventListener("click", async () => {
    const question = questionInput.value.trim();
    if (!question) {
      answerBox.innerHTML = '<p class="empty">先输入你想问这一步的问题。</p>';
      return;
    }
    askButton.disabled = true;
    answerBox.innerHTML = '<p class="empty">正在基于这个 step 的 trace 回答...</p>';
    try {
      const response = await fetch("/api/agent-step/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: data.user_query || els.queryInput.value,
          question,
          trace,
          upstream_traces: (data.traces || []).slice(0, selectedIndex),
          use_llm: els.useLlm.checked,
          llm_token: els.tokenInput.value.trim(),
          trust_env_proxy: els.trustEnvProxy.checked,
        }),
      });
      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Step question failed");
      }
      const result = await response.json();
      state.stepAnswers[key] = result.answer || "";
      answerBox.innerHTML = markdownLite(state.stepAnswers[key]);
    } catch (error) {
      answerBox.innerHTML = `<p class="empty">Error: ${escapeHtml(error.message)}</p>`;
    } finally {
      askButton.disabled = false;
    }
  });

  correctButton?.addEventListener("click", async () => {
    const instruction = correctionInput.value.trim();
    if (!instruction) {
      correctionInput.focus();
      return;
    }
    await restartFromTrace(data, trace, selectedIndex, instruction);
  });
}

function nextRevisionId(data) {
  const current = String(data.revision_id || "rev-1");
  const match = current.match(/rev-(\d+)/);
  const currentNumber = match ? Number(match[1]) : state.revisionCounter;
  state.revisionCounter = Math.max(state.revisionCounter + 1, currentNumber + 1);
  return `rev-${state.revisionCounter}`;
}

async function restartFromTrace(data, trace, selectedIndex, instruction) {
  const status = traceStatus(trace);
  if (status !== "done" && status !== "error") return;
  const preserved = (data.traces || []).slice(0, selectedIndex);
  const runId = data.run_id || `run-${Date.now()}`;
  const revisionId = nextRevisionId(data);
  const body = {
    ...workflowRequestBody(),
    query: data.user_query || els.queryInput.value,
    run_id: runId,
    revision_id: revisionId,
    restart_from_agent: trace.agent,
    correction_instruction: instruction,
    preserved_traces: preserved,
  };
  await startWorkflowStream(body, {
    initialData: {
      run_id: runId,
      revision_id: revisionId,
      user_query: body.query,
      traces: preserved,
      report: "",
      artifacts: {},
      artifact_urls: {},
      correction_instruction: instruction,
    },
    isCorrection: true,
  });
}

function renderDatasets(data) {
  const trace = findTrace(data, "DatasetSearchAgent");
  const output = trace?.output || {};
  if (trace && traceStatus(trace) === "running") {
    els.datasetsPanel.innerHTML = `<p class="empty">${escapeHtml(output.message || "DatasetSearch 正在验证数据线索和检索数据源。")}</p>`;
    return;
  }
  const datasets = Array.isArray(output) ? output : toArray(output.local_recommendations);
  const hints = Array.isArray(output) ? [] : toArray(output.research_derived_dataset_hints);
  const webResults = Array.isArray(output) ? [] : toArray(output.web_dataset_results);
  const nonDownloadable = Array.isArray(output) ? [] : toArray(output.non_downloadable_but_valuable);
  if (!datasets.length && !hints.length && !webResults.length) {
    els.datasetsPanel.innerHTML = '<p class="empty">No datasets yet.</p>';
    return;
  }
  const localHtml = datasets
    .map(
      (item) => `
        <div class="dataset-item">
          <h3>${escapeHtml(item.name)} <span class="score">${escapeHtml(item.score)}</span></h3>
          <p>${escapeHtml(item.reason)}</p>
          <p><strong>Provider</strong> ${escapeHtml(item.provider)}</p>
          <p><strong>Access</strong> ${escapeHtml(item.access)}</p>
          <p>${escapeHtml(item.notes)}</p>
        </div>
      `
    )
    .join("");
  const hintHtml = hints
    .map(
      (item) => `
        <div class="dataset-item">
          <h3>${escapeHtml(item.dataset)} <span class="score">${escapeHtml(item.value_score)}</span></h3>
          <p>${escapeHtml(item.judgement)}</p>
          <p><strong>Methods</strong> ${escapeHtml(joinText(item.methods, ", ", "未识别"))}</p>
          <p><strong>Outputs</strong> ${escapeHtml(joinText(item.outputs, ", ", "未识别"))}</p>
          <p><strong>Known site</strong> ${escapeHtml(item.known_site?.url || "待搜索")}</p>
        </div>
      `
    )
    .join("");
  const webHtml = webResults
    .slice(0, 10)
    .map(
      (item) => `
        <div class="dataset-item">
          <h3>${escapeHtml(item.dataset || item.title)}</h3>
          <p>${escapeHtml(item.title || "")}</p>
          <p>${escapeHtml(item.snippet || item.access_type || "")}</p>
          ${item.url ? `<a class="paper-link" href="${escapeHtml(item.url)}" target="_blank" rel="noreferrer">Open source</a>` : ""}
        </div>
      `
    )
    .join("");
  const manualHtml = nonDownloadable.length
    ? `<div class="metric-block"><p><strong>Manual sources worth keeping</strong></p>${nonDownloadable
        .map((item) => `<p>${escapeHtml(item.dataset)}: ${escapeHtml(item.reason)} ${escapeHtml(item.url || "")}</p>`)
        .join("")}</div>`
    : "";
  els.datasetsPanel.innerHTML = localHtml + hintHtml + webHtml + manualHtml;
}

function renderPapers(data) {
  const trace = findTrace(data, "DeepResearchAgent");
  const research = trace?.output || {};
  const papers = toArray(research.papers);
  const candidatePapers = toArray(research.candidate_papers);
  const errors = research.errors || {};
  const queries = toArray(research.queries);
  const screening = research.screening || {};
  const sourceStatus = research.source_status || {};
  const isRunning = trace && traceStatus(trace) === "running";

  if (isRunning) {
    const queryHtml = queries.length
      ? `<div class="metric-block"><p><strong>Queries</strong></p>${queries.map((query) => `<p>${escapeHtml(query)}</p>`).join("")}</div>`
      : "";
    const screeningHtml = screening && Object.keys(screening).length
      ? `<div class="metric-block"><p><strong>Screening</strong> ${escapeHtml(JSON.stringify(screening))}</p></div>`
      : "";
    const sourceHtml = Object.keys(sourceStatus).length
      ? `<div class="metric-block"><p><strong>Literature APIs</strong></p>${Object.values(sourceStatus)
          .map(
            (item) =>
              `<p>${escapeHtml(item.source)} · ${escapeHtml(item.returned)} papers · ${escapeHtml(item.error ? "error" : "ok")}</p>`
          )
          .join("")}</div>`
      : "";
    const visiblePapers = papers.length ? papers : candidatePapers;
    const paperHtml = visiblePapers.length
      ? visiblePapers
          .slice(0, 6)
          .map(
            (paper) => `
              <div class="paper-item">
                <h3>${escapeHtml(paper.title || "Untitled")}</h3>
                <div class="paper-meta">${escapeHtml([paper.source, paper.year, paper.venue].filter(Boolean).join(" · "))}</div>
                <p>${escapeHtml((paper.abstract || "").slice(0, 220))}</p>
                <p><strong>Input</strong> ${escapeHtml(joinText(paper.input_output_data?.input_data, ", ", "抽取中"))}</p>
                <p><strong>Output</strong> ${escapeHtml(joinText(paper.input_output_data?.output_data, ", ", "抽取中"))}</p>
                <p><strong>Data</strong> ${escapeHtml(joinText(paper.input_output_data?.data_sources, ", ", "抽取中"))}</p>
              </div>
            `
          )
          .join("")
      : "";
    const errorText = Object.entries(errors)
      .map(([source, values]) => `${source}: ${joinText(toArray(values).slice(0, 1), " | ")}`)
      .join("\n");
    els.papersPanel.innerHTML = `
      <p class="empty">${escapeHtml(research.message || "DeepResearch 正在运行。")}</p>
      ${queryHtml}
      ${sourceHtml}
      ${screeningHtml}
      ${paperHtml}
      ${errorText ? `<pre><code>${escapeHtml(errorText)}</code></pre>` : ""}
    `;
    return;
  }

  if (!papers.length) {
    const errorText = Object.entries(errors)
      .map(([source, values]) => `${source}: ${joinText(toArray(values).slice(0, 2), " | ")}`)
      .join("\n");
    els.papersPanel.innerHTML = `
      <p class="empty">No papers yet.</p>
      <pre><code>${escapeHtml(errorText || "DeepResearch 未运行，或当前网络无法访问文献 API。")}</code></pre>
    `;
    return;
  }

  const queryHtml = queries.length
    ? `<div class="metric-block"><p><strong>Queries</strong></p>${queries
        .map((query) => `<p>${escapeHtml(query)}</p>`)
        .join("")}<p><strong>Screening</strong> ${escapeHtml(JSON.stringify(screening))}</p></div>`
    : "";

  els.papersPanel.innerHTML =
    queryHtml +
    papers
      .map((paper) => {
        const datasets = joinText(paper.datasets, ", ", "未识别");
        const methods = joinText(paper.methods, ", ", "未识别");
        const authors = joinText(toArray(paper.authors).slice(0, 3), ", ");
        const io = paper.input_output_data || {};
        return `
          <div class="paper-item">
            <h3>${escapeHtml(paper.title || "Untitled")}</h3>
            <div class="paper-meta">${escapeHtml([paper.source, paper.year, paper.venue].filter(Boolean).join(" · "))}</div>
            <p><strong>Relevance</strong> ${escapeHtml(paper.relevance_score ?? "NA")} ${escapeHtml(paper.relevance_reason || "")}</p>
            <p>${escapeHtml(authors)}</p>
            <p><strong>Datasets</strong> ${escapeHtml(datasets)}</p>
            <p><strong>Methods</strong> ${escapeHtml(methods)}</p>
            <p><strong>Input</strong> ${escapeHtml(joinText(io.input_data, ", ", "未识别"))}</p>
            <p><strong>Output</strong> ${escapeHtml(joinText(io.output_data, ", ", "未识别"))}</p>
            <p><strong>Fulltext</strong> ${paper.fulltext_available ? "yes" : "no"} ${paper.pdf_path ? "· PDF downloaded" : ""}</p>
            <p>${escapeHtml((paper.abstract || "").slice(0, 260))}</p>
            ${paper.url ? `<a class="paper-link" href="${escapeHtml(paper.url)}" target="_blank" rel="noreferrer">Open paper</a>` : ""}
          </div>
        `;
      })
      .join("");
}

function renderCode(data) {
  const trace = findTrace(data, "CodeAgent");
  if (trace && traceStatus(trace) === "running") {
    els.codePanel.innerHTML = `<p class="empty">${escapeHtml(trace.output?.message || "CodeAgent 正在运行处理示例。")}</p>`;
    return;
  }
  const code = trace?.output?.generated_code || "No generated code yet.";
  const metrics = trace?.output?.metrics || {};
  const bg = metrics.background_vs_station || {};
  const analysis = metrics.analysis_vs_station || {};
  els.codePanel.innerHTML = `
    <div class="metric-block">
      <p><strong>Method</strong> ${escapeHtml(trace?.output?.method || "")}</p>
      <p><strong>Background RMSE</strong> ${escapeHtml(bg.rmse ?? "NA")}</p>
      <p><strong>Analysis RMSE</strong> ${escapeHtml(analysis.rmse ?? "NA")}</p>
    </div>
    <pre><code>${escapeHtml(code)}</code></pre>
  `;
}

function renderCharts(data) {
  const trace = findTrace(data, "CodeAgent");
  if (!trace || traceStatus(trace) === "running") {
    els.chartsPanel.innerHTML = '<p class="empty">Chart will appear after CodeAgent finishes.</p>';
    return;
  }
  const url = data.artifact_urls?.assimilation_plot || "/api/artifacts/assimilated_field.png";
  els.chartsPanel.innerHTML = `
    <img class="chart-image" src="${escapeHtml(url)}?t=${Date.now()}" alt="Assimilation analysis chart" />
  `;
}

function renderReport(data) {
  const decompositionHtml = renderDecompositionReport(data);
  const correctionHtml = data.correction_instruction
    ? `<section class="correction-banner"><strong>Human correction</strong><p>${escapeHtml(data.correction_instruction)}</p></section>`
    : "";
  if (data.report) {
    els.report.innerHTML = `
      ${correctionHtml}
      ${decompositionHtml}
      ${decompositionHtml ? '<div class="report-divider"></div>' : ""}
      <section class="final-report">${markdownLite(data.report)}</section>
    `;
    return;
  }
  const progressHtml = renderProgressReport(data);
  els.report.innerHTML =
    correctionHtml || decompositionHtml || progressHtml
      ? `${correctionHtml}${decompositionHtml}${progressHtml}`
      : markdownLite("No report yet.");
}

function renderAll(data) {
  state.latest = data;
  const traces = data.traces || [];
  if (!state.tracePinned && traces.length) {
    state.selectedTraceIndex = traces.length - 1;
  } else if (!traces[state.selectedTraceIndex] && traces.length) {
    state.selectedTraceIndex = traces.length - 1;
  }
  renderTrace(data);
  renderTraceDetail(data);
  renderReport(data);
  renderDatasets(data);
  renderPapers(data);
  renderCode(data);
  renderCharts(data);
}

function activateTab(tabName) {
  const button = document.querySelector(`.tab[data-tab="${tabName}"]`);
  const panel = document.getElementById(`${tabName}Panel`);
  if (!button || !panel) return;
  document.querySelectorAll(".tab").forEach((tab) => tab.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach((item) => item.classList.remove("active"));
  button.classList.add("active");
  panel.classList.add("active");
}

function followEventPanel(event) {
  if (!state.autoFollow) return;
  if (event.agent === "DeepResearchAgent") activateTab("papers");
  if (event.agent === "DatasetSearchAgent") activateTab("datasets");
  if (event.agent === "CodeAgent") activateTab(event.event === "agent_done" ? "charts" : "code");
}

async function checkHealth() {
  try {
    const response = await fetch("/api/health");
    if (!response.ok) throw new Error("health failed");
    els.healthStatus.textContent = "online";
    els.healthStatus.classList.add("ok");
  } catch {
    els.healthStatus.textContent = "offline";
    els.healthStatus.classList.remove("ok");
  }
}

function workflowRequestBody() {
  return {
    query: els.queryInput.value,
    use_llm: els.useLlm.checked,
    llm_token: els.tokenInput.value.trim(),
    enable_research: els.enableResearch.checked,
    openalex_api_key: els.openalexKeyInput.value.trim(),
    crossref_mailto: els.crossrefMailtoInput.value.trim(),
    semantic_scholar_api_key: els.semanticScholarKeyInput.value.trim(),
    trust_env_proxy: els.trustEnvProxy.checked,
  };
}

async function consumeWorkflowStream(response, streamId) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line);
      if (event.event === "workflow_error") {
        throw new Error(event.message || "Workflow failed");
      }
      if (streamId === state.activeStreamId && event.data) {
        renderAll(event.data);
        followEventPanel(event);
      }
    }
  }
  if (buffer.trim()) {
    const event = JSON.parse(buffer);
    if (event.event === "workflow_error") throw new Error(event.message || "Workflow failed");
    if (streamId === state.activeStreamId && event.data) {
      renderAll(event.data);
      followEventPanel(event);
    }
  }
}

async function startWorkflowStream(body, options = {}) {
  if (state.activeController) {
    state.activeController.abort();
  }
  const streamId = state.activeStreamId + 1;
  state.activeStreamId = streamId;
  const controller = new AbortController();
  state.activeController = controller;
  state.autoFollow = true;
  if (!options.isCorrection) {
    state.selectedTraceIndex = null;
    state.tracePinned = false;
  }
  els.runButton.disabled = true;
  els.runButton.textContent = options.isCorrection ? t("rerunning") : t("running");
  renderAll(
    options.initialData || {
      user_query: body.query,
      run_id: body.run_id || "",
      revision_id: body.revision_id || "rev-1",
      traces: [],
      report: "",
      artifacts: {},
      artifact_urls: {},
    }
  );
  try {
    const response = await fetch("/api/workflows/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || "Workflow failed");
    }
    await consumeWorkflowStream(response, streamId);
  } catch (error) {
    if (error.name !== "AbortError" && streamId === state.activeStreamId) {
      els.report.innerHTML = `<h2>Error</h2><p>${escapeHtml(error.message)}</p>`;
    }
  } finally {
    if (streamId === state.activeStreamId) {
      state.autoFollow = false;
      state.activeController = null;
      els.runButton.disabled = false;
      els.runButton.textContent = t("runWorkflow");
    }
  }
}

async function runWorkflow(event) {
  event.preventDefault();
  state.revisionCounter = 1;
  const runId = `run-${Date.now()}`;
  await startWorkflowStream({ ...workflowRequestBody(), run_id: runId, revision_id: "rev-1" });
}

async function loadLatest() {
  try {
    const response = await fetch("/api/workflows/latest");
    if (!response.ok) return;
    const data = await response.json();
    data.artifact_urls = data.artifact_urls || {};
    renderAll(data);
  } catch {
    // Keep the initial view if no run has happened yet.
  }
}

const translatedLabels = {
  en: {
    assimilation: "assimilation / station-to-grid",
    downscaling: "downscaling",
    model_selection: "multi-model dataset selection",
    extreme_distribution: "extremes / Gamma / skewed distribution",
    bias_correction: "forecast bias correction",
    general: "general meteorological data processing",
    literature_review: "literature review",
    dataset_discovery: "dataset discovery",
    processing_plan: "processing plan",
    code_execution: "code execution",
    precipitation: "precipitation",
    temperature: "temperature",
    wind: "wind",
    humidity: "humidity",
    radiation: "radiation",
    "forecast product": "forecast product",
    "bias-corrected field": "bias-corrected field",
    "gridded field": "gridded field",
    "figures/charts": "figures/charts",
    "evaluation metrics": "evaluation metrics",
  },
  zh: {
    assimilation: "同化 / 站点转格点",
    downscaling: "降尺度",
    model_selection: "多模式数据选择",
    extreme_distribution: "极值 / Gamma / 偏态处理",
    bias_correction: "预报订正",
    general: "综合气象数据处理",
    literature_review: "文献调研",
    dataset_discovery: "数据发现",
    processing_plan: "处理方案",
    code_execution: "代码执行",
    precipitation: "降水",
    temperature: "气温",
    wind: "风场",
    humidity: "湿度",
    radiation: "辐射",
    "forecast product": "预报产品",
    "bias-corrected field": "订正后场",
    "gridded field": "栅格场",
    "figures/charts": "图表",
    "evaluation metrics": "评估指标",
  },
};

const translatedAgentActions = {
  en: {
    DecomposerAgent: "Identify task type, intent, variables, region, temporal scale, and downstream agent routing.",
    ForumAnalysisAgent: "Use the QA benchmark to add real user pain points and task constraints.",
    DeepResearchAgent: "Generate literature queries, screen relevant papers, extract input/output/data/method, and summarize cross-paper patterns.",
    DatasetSearchAgent: "Validate mentioned datasets and search for download portals, source websites, or manual access paths.",
    ProcessingPlannerAgent: "Turn dataset and paper evidence into quality control, interpolation, assimilation, distribution diagnostics, and evaluation steps.",
    CodeAgent: "Run or generate a Python demo and output processing metrics, code, and charts.",
    ReportAgent: "Summarize trace, papers, data sources, processing advice, code, and figures.",
  },
  zh: {
    DecomposerAgent: "识别任务类型、研究意图、变量、区域、时间尺度，并生成后续 agent 路由。",
    ForumAnalysisAgent: "对照论坛 QA benchmark，补充真实用户常见痛点和任务约束。",
    DeepResearchAgent: "生成文献检索 query，筛选主题相关论文，抽取 input / output / data / method，并总结跨论文规律。",
    DatasetSearchAgent: "验证论文和任务中提到的数据源，联网搜索可下载入口、数据网站和人工获取路径。",
    ProcessingPlannerAgent: "把数据源和论文规律转成质控、插值、同化、偏态处理与评估指标方案。",
    CodeAgent: "运行或生成 Python demo，输出同化/处理指标、代码和图表。",
    ReportAgent: "汇总 trace、文献、数据源、处理建议、代码和图表，形成最终报告。",
  },
};

function humanLabel(value) {
  const text = String(value ?? "").trim();
  if (!text) return "";
  return translatedLabels[state.lang]?.[text] || text.replaceAll("_", " ");
}

function joinLabels(value, separator = state.lang === "zh" ? "、" : ", ", fallback = t("unidentified")) {
  const labels = toArray(value).map(humanLabel).filter(Boolean);
  return labels.length ? labels.join(separator) : fallback;
}

function renderTaskCard(task, index) {
  const agent = task.agent || `Agent ${index + 1}`;
  const action = translatedAgentActions[state.lang]?.[agent] || task.task || task.description || "Run this subtask.";
  const inputs = joinLabels(task.inputs, " / ", state.lang === "zh" ? "上一步输出" : "previous output");
  const outputs = joinLabels(task.outputs, " / ", state.lang === "zh" ? "下游可用结果" : "downstream result");
  return `
    <li class="decomp-task">
      <div class="task-order">${escapeHtml(index + 1)}</div>
      <div>
        <h3>${escapeHtml(agent)}</h3>
        <p>${escapeHtml(action)}</p>
        <div class="task-meta">
          <span>${escapeHtml(t("input"))}: ${escapeHtml(inputs)}</span>
          <span>${escapeHtml(t("output"))}: ${escapeHtml(outputs)}</span>
        </div>
      </div>
    </li>
  `;
}

function renderDecompositionReport(data) {
  const trace = findTrace(data, "DecomposerAgent");
  if (!trace) return "";
  const output = trace.output || {};
  if (traceStatus(trace) === "running") {
    return `
      <section class="decomposition-report">
        <div class="report-eyebrow">Step 1 · DecomposerAgent</div>
        <h2>${escapeHtml(t("analyzingTask"))}</h2>
        <p>${escapeHtml(output.message || t("decomposerRunning"))}</p>
      </section>
    `;
  }
  if (!output || typeof output !== "object") return "";

  const requirements = output.query_requirements || {};
  const runOrder = toArray(output.run_order || output.required_agents);
  const tasks = toArray(output.agent_tasks || output.tasks).filter((task) => task && typeof task === "object");
  const downstreamTasks = tasks.filter((task) => task.agent !== "DecomposerAgent");
  const routingText = runOrder.length ? runOrder.join(" → ") : downstreamTasks.map((task) => task.agent).join(" → ");
  return `
    <section class="decomposition-report">
      <div class="report-eyebrow">Step 1 · DecomposerAgent</div>
      <h2>${escapeHtml(t("taskDecomposition"))}</h2>
      <p class="decomp-query">${escapeHtml(data.user_query || "")}</p>
      <div class="decomp-grid">
        <div>
          <span class="field-label">${escapeHtml(t("taskType"))}</span>
          <strong>${escapeHtml(humanLabel(output.task_type || requirements.task_type || "general"))}</strong>
        </div>
        <div>
          <span class="field-label">${escapeHtml(t("researchIntent"))}</span>
          <strong>${escapeHtml(joinLabels(requirements.intents))}</strong>
        </div>
        <div>
          <span class="field-label">${escapeHtml(t("variables"))}</span>
          <strong>${escapeHtml(joinLabels(output.variables || requirements.variables))}</strong>
        </div>
        <div>
          <span class="field-label">${escapeHtml(t("regionTime"))}</span>
          <strong>${escapeHtml(`${joinLabels(requirements.regions, ", ", t("unspecifiedRegion"))}; ${joinLabels(requirements.temporal_scales, ", ", t("unspecifiedTime"))}`)}</strong>
        </div>
        <div>
          <span class="field-label">${escapeHtml(t("targetOutputs"))}</span>
          <strong>${escapeHtml(joinLabels(requirements.target_outputs))}</strong>
        </div>
        <div>
          <span class="field-label">${escapeHtml(t("methodHints"))}</span>
          <strong>${escapeHtml(joinLabels(requirements.methods))}</strong>
        </div>
      </div>
      <div class="routing-line">
        <span>${escapeHtml(t("routeOrder"))}</span>
        <strong>${escapeHtml(routingText || "pending")}</strong>
      </div>
      ${downstreamTasks.length ? `<ol class="decomp-tasks">${downstreamTasks.map(renderTaskCard).join("")}</ol>` : ""}
    </section>
  `;
}

function renderProgressReport(data) {
  const running = (data.traces || []).find((trace) => traceStatus(trace) === "running");
  if (!running) return "";
  return `
    <section class="progress-report">
      <div class="report-eyebrow">${escapeHtml(t("running"))}</div>
      <h2>${escapeHtml(running.agent)}</h2>
      <p>${escapeHtml(running.output?.message || "Agent is running.")}</p>
    </section>
  `;
}

function renderTraceDetail(data) {
  const traces = data.traces || [];
  if (!traces.length) {
    els.traceDetail.innerHTML = `<p class="empty">${escapeHtml(t("traceEmpty"))}</p>`;
    return;
  }
  const selectedIndex =
    state.selectedTraceIndex !== null && traces[state.selectedTraceIndex] ? state.selectedTraceIndex : traces.length - 1;
  const trace = traces[selectedIndex];
  const status = traceStatus(trace);
  const key = traceKey(trace, selectedIndex);
  const answer = state.stepAnswers[key] || "";
  const questionDraft = state.stepQuestions[key] || "";
  const correctionDraft = state.stepCorrections[key] || "";
  const canCorrect = status === "done" || status === "error";
  state.selectedTraceIndex = selectedIndex;
  els.traceDetail.innerHTML = `
    <div class="detail-head">
      <h3>${escapeHtml(trace.agent)}</h3>
      <span class="trace-badge">${escapeHtml(status)}</span>
    </div>
    <p class="detail-action">${escapeHtml(trace.action)}</p>
    ${traceSummary(trace)}
    <div class="step-tools">
      <label class="step-label" for="stepQuestion">${escapeHtml(t("askThisStep"))}</label>
      <textarea id="stepQuestion" class="step-textarea" rows="3" placeholder="${escapeHtml(t("askPlaceholder"))}">${escapeHtml(questionDraft)}</textarea>
      <div class="step-actions">
        <button class="secondary-button" type="button" id="askStepButton">${escapeHtml(t("askButton"))}</button>
      </div>
      <div class="step-answer" id="stepAnswer">${answer ? markdownLite(answer) : `<p class="empty">${escapeHtml(t("askEmpty"))}</p>`}</div>
    </div>
    <div class="step-tools correction-tools">
      <label class="step-label" for="correctionInstruction">${escapeHtml(t("correctFromStep"))}</label>
      <textarea id="correctionInstruction" class="step-textarea" rows="3" placeholder="${escapeHtml(t("correctPlaceholder"))}">${escapeHtml(correctionDraft)}</textarea>
      <div class="step-actions">
        <button class="danger-button" type="button" id="correctStepButton" ${canCorrect ? "" : "disabled"}>${escapeHtml(t("correctButton"))}</button>
      </div>
      <p class="step-hint">${escapeHtml(canCorrect ? t("correctHintReady") : t("correctHintDisabled"))}</p>
    </div>
    <details class="raw-output">
      <summary>${escapeHtml(t("fullOutputJson"))}</summary>
      <pre><code>${escapeHtml(compactJson(trace.output))}</code></pre>
    </details>
  `;
  bindTraceDetailActions(data, trace, selectedIndex, key);
}

function renderTrace(data) {
  const traces = data.traces || [];
  els.traceList.innerHTML = traces
    .map((trace, index) => {
      const status = traceStatus(trace);
      const active = index === state.selectedTraceIndex ? "active" : "";
      const label = status === "running" ? "running" : status === "error" ? "error" : status === "superseded" ? "old" : "done";
      return `
        <li class="trace-item ${status} ${active}">
          <button class="trace-button" type="button" data-index="${index}">
            <div class="trace-head">
              <div class="trace-agent">${index + 1}. ${escapeHtml(trace.agent)}</div>
              <span class="trace-badge">${escapeHtml(label)}</span>
            </div>
            <div class="trace-action">${escapeHtml(trace.action)}</div>
            <div class="trace-output">${escapeHtml(shortOutput(trace.output))}</div>
          </button>
        </li>
      `;
    })
    .join("");
  els.traceList.querySelectorAll(".trace-button").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedTraceIndex = Number(button.dataset.index);
      state.tracePinned = true;
      renderTrace(state.latest || data);
      renderTraceDetail(state.latest || data);
    });
  });
}

function bindTraceDetailActions(data, trace, selectedIndex, key) {
  const askButton = document.getElementById("askStepButton");
  const correctButton = document.getElementById("correctStepButton");
  const questionInput = document.getElementById("stepQuestion");
  const answerBox = document.getElementById("stepAnswer");
  const correctionInput = document.getElementById("correctionInstruction");

  questionInput?.addEventListener("input", () => {
    state.stepQuestions[key] = questionInput.value;
  });
  correctionInput?.addEventListener("input", () => {
    state.stepCorrections[key] = correctionInput.value;
  });

  askButton?.addEventListener("click", async () => {
    const question = questionInput.value.trim();
    if (!question) {
      answerBox.innerHTML = `<p class="empty">${escapeHtml(t("askMissing"))}</p>`;
      return;
    }
    askButton.disabled = true;
    answerBox.innerHTML = `<p class="empty">${escapeHtml(t("askRunning"))}</p>`;
    try {
      const response = await fetch("/api/agent-step/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: data.user_query || els.queryInput.value,
          question,
          trace,
          upstream_traces: (data.traces || []).slice(0, selectedIndex),
          use_llm: els.useLlm.checked,
          llm_token: els.tokenInput.value.trim(),
          trust_env_proxy: els.trustEnvProxy.checked,
        }),
      });
      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Step question failed");
      }
      const result = await response.json();
      state.stepAnswers[key] = result.answer || "";
      answerBox.innerHTML = markdownLite(state.stepAnswers[key]);
    } catch (error) {
      answerBox.innerHTML = `<p class="empty">Error: ${escapeHtml(error.message)}</p>`;
    } finally {
      askButton.disabled = false;
    }
  });

  correctButton?.addEventListener("click", async () => {
    const instruction = correctionInput.value.trim();
    if (!instruction) {
      correctionInput.focus();
      return;
    }
    await restartFromTrace(data, trace, selectedIndex, instruction);
  });
}

document.querySelectorAll(".tab").forEach((button) => {
  button.addEventListener("click", () => {
    state.autoFollow = false;
    activateTab(button.dataset.tab);
  });
});

els.queryForm.addEventListener("submit", runWorkflow);
els.loadLatest.addEventListener("click", loadLatest);
applyLanguage();
initColumnResizers();
checkHealth();
loadLatest();
