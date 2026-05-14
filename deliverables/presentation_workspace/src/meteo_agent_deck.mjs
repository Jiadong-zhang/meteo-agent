import fs from "node:fs/promises";
import path from "node:path";

const {
  Presentation,
  PresentationFile,
  row,
  column,
  grid,
  layers,
  panel,
  text,
  image,
  shape,
  chart,
  rule,
  fill,
  hug,
  fixed,
  wrap,
  grow,
  fr,
  auto,
} = await import("@oai/artifact-tool");

const W = 1920;
const H = 1080;
const FONT = "Microsoft YaHei";
const C = {
  paper: "#F6F1E8",
  ink: "#172026",
  muted: "#5D6973",
  faint: "#E5DFD3",
  teal: "#0F766E",
  teal2: "#14B8A6",
  blue: "#2563EB",
  amber: "#D97706",
  red: "#B91C1C",
  violet: "#6D28D9",
  green: "#15803D",
  white: "#FFFFFF",
  dark: "#102A43",
};
const FONT_SCALE = 1.08;
const assimilationDataUrl = `data:image/png;base64,${await fs.readFile("scratch/assets/assimilated_field.png", "base64")}`;

function saveBlob(blob, filePath) {
  return blob.arrayBuffer().then((ab) => fs.writeFile(filePath, Buffer.from(ab)));
}

function tx(value, opts = {}) {
  const baseSize = opts.size ?? 28;
  const style = {
    fontFamily: FONT,
    fontSize: Math.round(baseSize * (opts.scale ?? FONT_SCALE)),
    color: opts.color ?? C.ink,
    bold: opts.bold ?? false,
    italic: opts.italic ?? false,
    ...opts.style,
  };
  return text(value, {
    name: opts.name,
    width: opts.width ?? fill,
    height: opts.height ?? hug,
    columnSpan: opts.columnSpan,
    rowSpan: opts.rowSpan,
    style,
  });
}

function bullet(items, opts = {}) {
  return column({ name: opts.name, width: opts.width ?? fill, height: hug, gap: opts.gap ?? 14 }, items.map((item, i) =>
    row({ width: fill, height: hug, gap: 12, align: "start" }, [
      tx("·", { width: fixed(24), size: opts.size ?? 25, color: opts.color ?? C.teal, bold: true }),
      tx(item, { width: fill, size: opts.size ?? 25, color: opts.textColor ?? C.ink }),
    ]),
  ));
}

function tag(label, color = C.teal, fillColor = "#E6F5F2") {
  return panel(
    { width: hug, height: hug, padding: { x: 18, y: 8 }, fill: fillColor, borderRadius: 10 },
    tx(label, { width: hug, size: 19, color, bold: true }),
  );
}

function metric(value, label, color = C.teal) {
  return column({ width: fill, height: hug, gap: 8 }, [
    tx(value, { width: fill, size: 54, color, bold: true }),
    tx(label, { width: fill, size: 22, color: C.muted }),
  ]);
}

function smallPanel(children, opts = {}) {
  return panel(
    {
      name: opts.name,
      width: opts.width ?? fill,
      height: opts.height ?? hug,
      padding: opts.padding ?? { x: 28, y: 24 },
      fill: opts.fill ?? C.white,
      borderRadius: 8,
    },
    column({ width: fill, height: fill, gap: opts.gap ?? 12, justify: opts.justify ?? "center" }, children),
  );
}

function footer(source = "") {
  return row({ width: fill, height: hug, align: "center", justify: "between" }, [
    tx(source, { width: wrap(1380), size: 15, color: "#7A8288" }),
    tx("MeteoAgent · 结课项目汇报", { width: hug, size: 15, color: "#7A8288" }),
  ]);
}

function addSlide(pres, title, subtitle, body, opts = {}) {
  const slide = pres.slides.add();
  slide.compose(
    layers({ name: "slide-layers", width: fill, height: fill }, [
      shape({ name: "bg", width: fill, height: fill, fill: opts.bg ?? C.paper }),
      column({ name: "root", width: fill, height: fill, padding: { x: 116, y: 52 }, gap: 24 }, [
        column({ name: "title-stack", width: fill, height: hug, gap: 8 }, [
          tx(title, { name: "slide-title", width: fill, size: opts.titleSize ?? 48, bold: true, color: opts.titleColor ?? C.ink }),
          subtitle ? tx(subtitle, { name: "slide-subtitle", width: wrap(1320), size: 24, color: opts.subtitleColor ?? C.muted }) : null,
        ].filter(Boolean)),
        body,
        footer(opts.source ?? ""),
      ]),
    ]),
    { frame: { left: 0, top: 0, width: W, height: H }, baseUnit: 8 },
  );
  return slide;
}

function makeDeck() {
  const pres = Presentation.create({ slideSize: { width: W, height: H } });

  const cover = pres.slides.add();
  cover.compose(
    layers({ width: fill, height: fill }, [
      shape({ width: fill, height: fill, fill: C.paper }),
      shape({ width: fixed(620), height: fill, fill: "#E3F4F0" }),
      shape({ width: fixed(24), height: fill, fill: C.teal }),
      column({ width: fill, height: fill, padding: { x: 104, y: 92 }, gap: 28 }, [
        row({ width: fill, height: hug, justify: "between", align: "center" }, [
          tag("气象数据 Agent", C.teal, "#D9F2EC"),
          tx("现场展示 + 录屏版", { width: hug, size: 22, color: C.muted }),
        ]),
        column({ width: wrap(1220), height: hug, gap: 18 }, [
          tx("MeteoAgent", { width: fill, size: 112, bold: true, color: C.ink }),
          tx("面向气象研究生的数据检索、文献调研与处理方案多智能体系统", {
            width: wrap(1180),
            size: 39,
            color: C.dark,
            bold: true,
          }),
        ]),
        row({ width: fill, height: grow(1), align: "end", gap: 72 }, [
          column({ width: fixed(760), height: hug, gap: 18 }, [
            tx("从“我该找什么数据、怎么处理”到可执行工作流", { width: fill, size: 34, color: C.teal, bold: true }),
            tx("输入一个气象研究问题，系统分解任务、调研论文、推荐数据源、生成处理代码，并在前端逐步可视化 trace。", {
              width: fill,
              size: 25,
              color: C.muted,
            }),
          ]),
          grid({ width: fixed(700), height: fixed(320), columns: [fr(1), fr(1), fr(1)], rows: [fr(1), fr(1)], columnGap: 18, rowGap: 18 }, [
            smallPanel([tx("Forum QA", { size: 24, bold: true }), tx("100 条小 benchmark", { size: 20, color: C.muted })], { fill: "#FFF9ED" }),
            smallPanel([tx("DeepResearch", { size: 24, bold: true }), tx("论文筛选 + IO/data 抽取", { size: 20, color: C.muted })], { fill: "#EEF7FF" }),
            smallPanel([tx("Dataset", { size: 24, bold: true }), tx("数据源验证与联网检索", { size: 20, color: C.muted })], { fill: "#EFFAF4" }),
            smallPanel([tx("Processing", { size: 24, bold: true }), tx("同化 / Gamma / 指标", { size: 20, color: C.muted })], { fill: "#F4F0FF" }),
            smallPanel([tx("Code", { size: 24, bold: true }), tx("Python demo + 图表", { size: 20, color: C.muted })], { fill: "#FFF1F1" }),
            smallPanel([tx("Frontend", { size: 24, bold: true }), tx("Elicit 风格三栏", { size: 20, color: C.muted })], { fill: "#F1F5F9" }),
          ]),
        ]),
      ]),
    ]),
    { frame: { left: 0, top: 0, width: W, height: H }, baseUnit: 8 },
  );

  addSlide(pres, "项目背景：气象研究生的真实工作流很碎", "用户不是缺少信息，而是缺少一条能把问题、文献、数据、处理步骤串起来的路径。",
    grid({ width: fill, height: grow(1), columns: [fr(1.1), fr(1.1), fr(0.9)], columnGap: 28 }, [
      smallPanel([
        tx("现在怎么做", { size: 30, bold: true, color: C.teal }),
        bullet(["在气象家园、论坛或群里问具体问题", "在搜索引擎和论文库反复改关键词", "找到数据后再单独查处理脚本和绘图报错"], { size: 24 }),
      ], { fill: "#FFFFFF" }),
      smallPanel([
        tx("痛点是什么", { size: 30, bold: true, color: C.amber }),
        bullet(["需求描述通常不完整：区域、变量、时段、尺度会漏", "论文里有方法和数据线索，但很难迁移到自己的任务", "数据下载、预处理、同化、偏态处理分散在不同工具里"], { size: 24, color: C.amber }),
      ], { fill: "#FFF7E8" }),
      column({ width: fill, height: fill, gap: 22, justify: "center" }, [
        metric("1 个输入", "自然语言气象问题", C.teal),
        metric("N 个 agent", "分解、调研、检索、处理", C.violet),
        metric("1 条 trace", "可展示、可评估、可复盘", C.blue),
      ]),
    ]),
    { source: "需求来源：本项目气象家园 QA benchmark 与用户访谈式需求描述。" },
  );

  addSlide(pres, "实验问题与目标", "我们验证的不只是回答质量，还包括数据获取与处理流程是否真的跑得起来。",
    grid({ width: fill, height: grow(1), columns: [fr(1), fr(1)], rows: [auto, fr(1)], columnGap: 34, rowGap: 34 }, [
      tx("核心实验问题", { columnSpan: 2, size: 34, bold: true, color: C.ink }),
      smallPanel([
        tx("Q1：能否识别气象研究任务？", { size: 29, bold: true }),
        tx("从 query 中抽取任务类型、变量、区域、时间尺度、目标输出，并决定后续 agent 路由。", { size: 24, color: C.muted }),
        rule({ stroke: C.faint, weight: 2 }),
        tx("Q2：能否把文献转成可用线索？", { size: 29, bold: true }),
        tx("不只列论文，还要筛选主题、抽取 input/output/data/method，并总结多篇论文共性。", { size: 24, color: C.muted }),
      ], { fill: "#FFFFFF" }),
      smallPanel([
        tx("Q3：能否形成数据处理方案？", { size: 29, bold: true }),
        tx("推荐 ERA5/GFS/CMIP/站点等数据源，给出站点转栅格、nudging 同化、Gamma/偏态诊断与评估指标。", { size: 24, color: C.muted }),
        rule({ stroke: C.faint, weight: 2 }),
        tx("Q4：能否现场可视化？", { size: 29, bold: true }),
        tx("前端必须逐步推送每个 agent 的输出，并能点击 trace 查看中间内容。", { size: 24, color: C.muted }),
      ], { fill: "#FFFFFF" }),
    ]),
  );

  addSlide(pres, "创新点：小而完整的气象 Agent 原型", "创新不在“又做一个聊天框”，而在把论坛需求、文献证据、数据检索和处理代码放进同一条可评估工作流。",
    grid({ width: fill, height: grow(1), columns: [fr(1), fr(1), fr(1)], columnGap: 28 }, [
      smallPanel([
        tx("1. 小 benchmark", { size: 31, bold: true, color: C.teal }),
        tx("从气象家园公开问题构造 100 条 QA，用 query、answer、逐步解答作为效果与过程评估材料。", { size: 25, color: C.muted }),
      ], { fill: "#EEF9F5", height: fill }),
      smallPanel([
        tx("2. 多智能体架构", { size: 31, bold: true, color: C.violet }),
        tx("Decomposer 动态路由，DeepResearch 输出论文共性，DatasetSearch 验证数据源，CodeAgent 产出处理 demo。", { size: 25, color: C.muted }),
      ], { fill: "#F4F0FF", height: fill }),
      smallPanel([
        tx("3. 方向新", { size: 31, bold: true, color: C.amber }),
        tx("相关工作多集中在预报、极端天气诊断或大尺度气候发现；本项目面向“研究生找数据 + 做处理”的操作型痛点。", { size: 25, color: C.muted }),
      ], { fill: "#FFF7E8", height: fill }),
    ]),
  );

  addSlide(pres, "总体技术方案：先分解，再按证据链执行", "每个 agent 都有清晰输入输出，前端用流式事件把中间结果即时展示出来。",
    column({ width: fill, height: grow(1), gap: 26 }, [
      row({ width: fill, height: hug, gap: 16, align: "center" }, [
        tag("User Query", C.ink, "#FFFFFF"),
        tx("→", { width: hug, size: 34, color: C.muted }),
        tag("Decomposer", C.teal, "#DDF7F0"),
        tx("→", { width: hug, size: 34, color: C.muted }),
        tag("ForumAnalysis", C.amber, "#FFF2D8"),
        tx("→", { width: hug, size: 34, color: C.muted }),
        tag("DeepResearch", C.violet, "#F1E8FF"),
        tx("→", { width: hug, size: 34, color: C.muted }),
        tag("DatasetSearch", C.blue, "#E8F0FF"),
        tx("→", { width: hug, size: 34, color: C.muted }),
        tag("Planner/Code", C.green, "#E8F7ED"),
        tx("→", { width: hug, size: 34, color: C.muted }),
        tag("Report", C.ink, "#FFFFFF"),
      ]),
      grid({ width: fill, height: grow(1), columns: [fr(1.1), fr(1), fr(1)], columnGap: 28 }, [
        smallPanel([
          tx("模型与 API", { size: 30, bold: true }),
          bullet(["OpenAI-compatible Chat Completions", "endpoint 通过环境变量配置", "model_name 通过环境变量配置", "token 由前端或环境变量输入，不写入代码"], { size: 23 }),
        ], { fill: "#FFFFFF", height: fill }),
        smallPanel([
          tx("后端", { size: 30, bold: true }),
          bullet(["FastAPI 暴露工作流与 streaming endpoint", "Python agent 工作流直接执行，避免 .NET ProcessStartInfo 的慢启动环境问题", "联网 API 默认不走系统代理，避免 127.0.0.1:9 代理错误"], { size: 23, color: C.blue }),
        ], { fill: "#EEF5FF", height: fill }),
        smallPanel([
          tx("前端", { size: 30, bold: true }),
          bullet(["Elicit 风格三栏：trace / report / evidence", "每个 agent 可点击查看输出", "左右列可拖拽调宽，实时展示文献、数据源、代码和图表"], { size: 23, color: C.teal }),
        ], { fill: "#EFFAF4", height: fill }),
      ]),
    ]),
  );

  addSlide(pres, "Decomposer：每次 query 都重新做任务分解和路由", "它不是写死顺序，而是把意图转成 agent run_order 和 routing_graph。",
    grid({ width: fill, height: grow(1), columns: [fr(0.95), fr(1.05)], columnGap: 36 }, [
      smallPanel([
        tx("输入识别", { size: 30, bold: true, color: C.teal }),
        bullet(["任务类型：同化、降尺度、多模式选择、极端/偏态、一般调研", "意图：文献调研、数据发现、处理规划、代码执行", "变量 / 区域 / 时间尺度 / 目标输出"], { size: 24 }),
      ], { fill: "#FFFFFF", height: fill }),
      column({ width: fill, height: fill, gap: 18 }, [
        smallPanel([
          tx("示例 1：只要文献综述", { size: 26, bold: true }),
          tx("run_order = Decomposer → ForumAnalysis → DeepResearch → Report", { size: 23, color: C.muted }),
        ], { fill: "#F8FAFC" }),
        smallPanel([
          tx("示例 2：站点转栅格同化并出图", { size: 26, bold: true }),
          tx("run_order = Decomposer → ForumAnalysis → DeepResearch → DatasetSearch → ProcessingPlanner → Code → Report", { size: 23, color: C.muted }),
        ], { fill: "#F1F8F6" }),
        smallPanel([
          tx("路由评估", { size: 26, bold: true }),
          tx("最新评估按 Decomposer 规划的 expected_agents 计算 routing completion，而不是要求每条问题都必须调用 CodeAgent。", { size: 23, color: C.muted }),
        ], { fill: "#FFF7E8" }),
      ]),
    ]),
  );

  addSlide(pres, "DeepResearch：从“搜论文”升级为“提炼可迁移信息”", "核心输出不是论文列表，而是下一步数据检索和处理规划能使用的 evidence package。",
    grid({ width: fill, height: grow(1), columns: [fr(1.1), fr(1)], columnGap: 34 }, [
      column({ width: fill, height: fill, gap: 16 }, [
        smallPanel([tx("1 生成检索 query", { size: 25, bold: true }), tx("根据变量、方法、区域、目标输出生成多组英文/领域 query。", { size: 22, color: C.muted })], { fill: "#FFFFFF" }),
        smallPanel([tx("2 多源文献 API", { size: 25, bold: true }), tx("OpenAlex / arXiv / Crossref / Semantic Scholar；能下载 PDF 时抽取正文。", { size: 22, color: C.muted })], { fill: "#FFFFFF" }),
        smallPanel([tx("3 主题筛选", { size: 25, bold: true }), tx("用摘要、标题、关键词判断与 query 是否匹配，降低无关论文噪声。", { size: 22, color: C.muted })], { fill: "#FFFFFF" }),
        smallPanel([tx("4 IO/data/method 抽取", { size: 25, bold: true }), tx("总结论文里的 input、output、data source、processing method。", { size: 22, color: C.muted })], { fill: "#FFFFFF" }),
      ]),
      smallPanel([
        tx("向下游传递什么", { size: 31, bold: true, color: C.violet }),
        bullet(["matched_papers：可引用文献", "paper_io_data：每篇论文输入/输出/数据", "cross_paper_patterns：多篇论文共性规律", "dataset_hints：论文提到的数据源与链接"], { size: 25, color: C.violet }),
        rule({ stroke: C.faint, weight: 2 }),
        tx("示例规律", { size: 25, bold: true }),
        tx("降水订正任务常把 ERA5/GFS/站点观测作为输入，用 RMSE/MAE/相关系数评估，站点转格点通常需要质控与空间插值。", { size: 24, color: C.muted }),
      ], { fill: "#F5F0FF", height: fill }),
    ]),
    { source: "API 依据：OpenAlex / arXiv / Crossref / Semantic Scholar 官方文档。" },
  );

  addSlide(pres, "实验数据：从气象家园构造 100 条 QA benchmark", "query 是论坛问题，answer 合并最终回复和可解析的逐步解答；用于评估回答效果和流程 trace。",
    grid({ width: fill, height: grow(1), columns: [fr(1), fr(1.05)], columnGap: 34 }, [
      column({ width: fill, height: fill, gap: 22 }, [
        row({ width: fill, height: hug, gap: 30 }, [
          metric("100", "清洗后的 QA 记录", C.teal),
          metric("52", "包含逐步解答", C.blue),
        ]),
        row({ width: fill, height: hug, gap: 30 }, [
          metric("252.5", "平均问题字符数", C.amber),
          metric("670.5", "平均答案字符数", C.violet),
        ]),
        smallPanel([
          tx("爬取与清洗", { size: 27, bold: true }),
          bullet(["先单独运行爬虫和 QA 构造脚本", "过滤公告、灌水、无答案线程", "把教程/资源帖转成隐式“如何解决/复现”问题"], { size: 23 }),
        ], { fill: "#FFFFFF" }),
      ]),
      chart({
        name: "benchmark-topic-chart",
        chartType: "bar",
        width: fill,
        height: fill,
        config: {
          title: "QA benchmark 主题分布",
          categories: ["其他", "编程作图", "预报/降尺度", "数据下载", "极值/Gamma"],
          series: [{ name: "问题数", values: [66, 28, 8, 4, 2], color: C.teal }],
          legend: { show: false },
        },
      }),
    ]),
  );

  addSlide(pres, "数据处理能力：先推荐数据，再告诉你怎么处理", "面向气象研究生最常见的“找到数据后不知道怎么处理”。",
    grid({ width: fill, height: grow(1), columns: [fr(0.85), fr(1.15)], columnGap: 30 }, [
      column({ width: fill, height: fill, gap: 18 }, [
        smallPanel([tx("数据选择", { size: 27, bold: true, color: C.blue }), tx("ERA5、GFS、CMIP、站点观测、雷达/卫星等；能下载则给入口，不能下载但有价值则保留来源网站。", { size: 23, color: C.muted })], { fill: "#EEF5FF" }),
        smallPanel([tx("同化与插值", { size: 27, bold: true, color: C.green }), tx("示例实现 IDW 站点转栅格 + nudging analysis，用背景场和观测融合并输出 RMSE。", { size: 23, color: C.muted })], { fill: "#EFFAF4" }),
        smallPanel([tx("偏态/Gamma 处理", { size: 27, bold: true, color: C.amber }), tx("用于降水、极值、长尾分布诊断；输出可用于 SPI/SPEI 或异常识别的预处理建议。", { size: 23, color: C.muted })], { fill: "#FFF7E8" }),
      ]),
      image({
        name: "assimilation-output",
        dataUrl: assimilationDataUrl,
        contentType: "image/png",
        width: fill,
        height: fill,
        fit: "contain",
        alt: "IDW station-to-grid and nudging analysis output",
      }),
    ]),
  );

  addSlide(pres, "前端展示：Elicit 风格三栏，过程逐步推到前台", "现场展示时，观众可以看到 agent 正在做什么，而不是 20 分钟后突然吐出完整结果。",
    grid({ width: fill, height: grow(1), columns: [fr(0.75), fr(1.1), fr(0.85)], columnGap: 22 }, [
      smallPanel([
        tx("左侧 Trace", { size: 30, bold: true, color: C.teal }),
        bullet(["workflow_start", "agent_start / progress / done", "每个 agent 可点击查看 JSON 输出", "列宽可拖拽"], { size: 23 }),
      ], { fill: "#EFFAF4", height: fill }),
      smallPanel([
        tx("中间 Report", { size: 30, bold: true, color: C.ink }),
        bullet(["任务理解", "文献调研结论", "论文 input/output/data 摘要", "数据源推荐", "处理方案与结果"], { size: 25, color: C.ink }),
        rule({ stroke: C.faint, weight: 2 }),
        tx("报告区支持流式更新：DeepResearch 出结果后先展示文献，再继续更新数据源和代码。", { size: 24, color: C.muted }),
      ], { fill: "#FFFFFF", height: fill }),
      smallPanel([
        tx("右侧 Evidence", { size: 30, bold: true, color: C.violet }),
        bullet(["文献列表", "数据源链接", "生成代码", "同化图表", "artifact 路径"], { size: 23, color: C.violet }),
      ], { fill: "#F4F0FF", height: fill }),
    ]),
  );

  addSlide(pres, "评估方法：效果评估 + 过程评估", "这类系统不能只看最终文本像不像，还要检查每个中间环节是否按计划工作。",
    grid({ width: fill, height: grow(1), columns: [fr(1), fr(1)], columnGap: 34 }, [
      smallPanel([
        tx("效果评估", { size: 31, bold: true, color: C.blue }),
        bullet(["基于 QA benchmark 的关键词召回", "把论坛答案和逐步解答作为 gold", "评估最终报告 + trace 中是否覆盖关键术语", "适合作为早期可复现实验指标"], { size: 24, color: C.blue }),
      ], { fill: "#EEF5FF", height: fill }),
      smallPanel([
        tx("过程评估", { size: 31, bold: true, color: C.teal }),
        bullet(["routing completion：规划 agent 是否完成", "agent invocation：哪些 agent 被动态调用", "latency：快速模式和联网模式耗时", "process errors：记录 API 限流、下载失败等非阻塞错误"], { size: 24, color: C.teal }),
      ], { fill: "#EFFAF4", height: fill }),
    ]),
  );

  addSlide(pres, "实验结果：动态路由稳定，联网调研可用但受 API 限流影响", "CodeAgent 出现率不是失败率，而是 Decomposer 判断“这条任务是否需要代码”的结果。",
    grid({ width: fill, height: grow(1), columns: [fr(1), fr(1)], rows: [fr(1), auto], columnGap: 32, rowGap: 24 }, [
      chart({
        name: "evaluation-chart",
        chartType: "bar",
        width: fill,
        height: fill,
        config: {
          title: "关键指标",
          categories: ["关键词召回", "路由完成", "Dataset 调用", "Code 调用"],
          series: [
            { name: "100条快速评估", values: [41.63, 100, 91, 39], color: C.teal },
            { name: "5条联网样本", values: [41.33, 100, 100, 40], color: C.violet },
          ],
        },
      }),
      smallPanel([
        tx("主要结论", { size: 31, bold: true, color: C.ink }),
        bullet(["100 条无联网快速评估：平均关键词召回 0.4163，平均耗时 0.108s，路由完成率 100%。", "5 条带 DeepResearch 样本：平均关键词召回 0.4133，平均耗时 28.872s，路由完成率 100%。", "Semantic Scholar 出现 HTTP 429 限流，系统记录错误并继续使用 OpenAlex/arXiv/Crossref 等来源。"], { size: 24 }),
      ], { fill: "#FFFFFF", height: fill }),
      tx("注：关键词召回是弱指标，未来需要人工评分、数据源可用性评分和代码执行正确性评分。", { columnSpan: 2, size: 22, color: C.muted }),
    ]),
  );

  addSlide(pres, "相关工作：我们更靠近“研究生数据处理助手”", "现有工作证明气象/气候 agent 有价值，但多数目标不是论坛式数据获取与处理方案生成。",
    grid({ width: fill, height: grow(1), columns: [fr(1.15), fr(1)], columnGap: 32 }, [
      column({ width: fill, height: fill, gap: 14 }, [
        smallPanel([tx("Zephyrus", { size: 25, bold: true, color: C.teal }), tx("构建 weather science agent，连接 WeatherBench 2、地理查询、预报和气候模拟工具；更偏通用天气科学环境与 benchmark。", { size: 21, color: C.muted })], { fill: "#FFFFFF", padding: { x: 24, y: 18 } }),
        smallPanel([tx("HVR-Met", { size: 25, bold: true, color: C.red }), tx("面向极端天气诊断，以 Hypothesis-Verification-Replanning 闭环做成因分析；更偏专家诊断任务。", { size: 21, color: C.muted })], { fill: "#FFFFFF", padding: { x: 24, y: 18 } }),
        smallPanel([tx("EarthLink", { size: 25, bold: true, color: C.violet }), tx("面向气候科学 copilot，整合规划、代码执行、数据分析和物理推理；更偏大尺度科学发现。", { size: 21, color: C.muted })], { fill: "#FFFFFF", padding: { x: 24, y: 18 } }),
        smallPanel([tx("WeatherBench 2 / ClimaX", { size: 25, bold: true, color: C.blue }), tx("提供数据驱动天气模型 benchmark 或 foundation model；不是面向自然语言数据获取和处理流程的 agent。", { size: 21, color: C.muted })], { fill: "#FFFFFF", padding: { x: 24, y: 18 } }),
      ]),
      smallPanel([
        tx("本项目差异化", { size: 31, bold: true, color: C.teal }),
        bullet(["从论坛真实问题出发", "DeepResearch 抽取论文 input/output/data，而不止检索标题", "DatasetSearch 把文献线索落到数据源/网站", "CodeAgent 演示站点转栅格、nudging 同化、Gamma/偏态处理", "前端 trace 适合现场展示和流程评估"], { size: 25, color: C.teal }),
      ], { fill: "#EFFAF4", height: fill }),
    ]),
    { source: "Sources: Zephyrus arXiv:2510.04017; HVR-Met arXiv:2603.01121; EarthLink arXiv:2507.17311; WeatherBench 2 arXiv:2308.15560; ClimaX arXiv:2301.10343." },
  );

  addSlide(pres, "未来改进：从可演示原型到真正研究助手", "下一步最关键的是让用户在中间结果阶段能接管方向，并把每一步评估做细。",
    grid({ width: fill, height: grow(1), columns: [fr(1), fr(1), fr(1)], columnGap: 28 }, [
      smallPanel([
        tx("打断与重规划", { size: 30, bold: true, color: C.red }),
        tx("用户看到文献或数据源不对时，可以中断当前流程，要求 Decomposer 按新约束重排后续 agent。", { size: 24, color: C.muted }),
      ], { fill: "#FFF1F1", height: fill }),
      smallPanel([
        tx("Sub-session", { size: 30, bold: true, color: C.violet }),
        tx("运行过程中遇到不懂的中间概念，可以开一个不打断主流程的小会话追问，结束后回到主 trace。", { size: 24, color: C.muted }),
      ], { fill: "#F4F0FF", height: fill }),
      smallPanel([
        tx("更严谨评估", { size: 30, bold: true, color: C.teal }),
        tx("增加人工评分、数据可下载性检查、代码单元测试、同化指标对比，以及更高质量的论坛编码清洗。", { size: 24, color: C.muted }),
      ], { fill: "#EFFAF4", height: fill }),
    ]),
  );

  return pres;
}

const presentation = makeDeck();
await fs.rm("scratch/rendered", { recursive: true, force: true });
await fs.rm("scratch/pptx_rendered", { recursive: true, force: true });
await fs.mkdir("scratch/rendered", { recursive: true });
await fs.mkdir("scratch/pptx_rendered", { recursive: true });
await fs.mkdir("output", { recursive: true });

const pptxBlob = await PresentationFile.exportPptx(presentation);
await pptxBlob.save("output/output.pptx");

let index = 1;
for (const slide of presentation.slides.items) {
  const png = await presentation.export({ slide, format: "png" });
  await saveBlob(png, path.join("scratch", "rendered", `slide-${String(index).padStart(2, "0")}.png`));
  index += 1;
}

const savedDeck = await fs.readFile("output/output.pptx");
const reloaded = await PresentationFile.importPptx(savedDeck);
index = 1;
for (const slide of reloaded.slides.items) {
  const png = await reloaded.export({ slide, format: "png" });
  await saveBlob(png, path.join("scratch", "pptx_rendered", `slide-${String(index).padStart(2, "0")}.png`));
  index += 1;
}

await fs.copyFile("output/output.pptx", "../MeteoAgent_汇报PPT.pptx");
console.log(JSON.stringify({
  slides: presentation.slides.items.length,
  pptx: path.resolve("output/output.pptx"),
  copied_to: path.resolve("../MeteoAgent_汇报PPT.pptx"),
  source_previews: path.resolve("scratch/rendered"),
  pptx_previews: path.resolve("scratch/pptx_rendered"),
}, null, 2));
