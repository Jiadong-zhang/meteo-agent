from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "deliverables"
ASSET_DIR = OUT_DIR / "report_assets"
DOCX_PATH = OUT_DIR / "MeteoAgent_实验报告.docx"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


FAST = load_json(ROOT / "outputs/evaluation_fast/evaluation_summary.json")
FULL = load_json(ROOT / "outputs/evaluation_full_sample/evaluation_summary.json")


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill.replace("#", ""))
    tc_pr.append(shd)


def set_cell_text(cell, text: str, bold: bool = False, color: str | None = None) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(9.5)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color.replace("#", ""))
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def style_doc(doc: Document) -> None:
    sec = doc.sections[0]
    sec.top_margin = Cm(2.1)
    sec.bottom_margin = Cm(1.8)
    sec.left_margin = Cm(2.1)
    sec.right_margin = Cm(2.1)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.18
    normal.paragraph_format.space_after = Pt(5)

    for name, size, color in [
        ("Heading 1", 18, "0F766E"),
        ("Heading 2", 14, "172026"),
        ("Heading 3", 12, "2563EB"),
    ]:
        style = styles[name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(4)


def add_title(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("MeteoAgent")
    r.font.name = "Microsoft YaHei"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    r.font.size = Pt(30)
    r.font.bold = True
    r.font.color.rgb = RGBColor.from_string("172026")

    p = doc.add_paragraph()
    r = p.add_run("面向气象研究生的数据检索、文献调研与处理方案多智能体系统")
    r.font.name = "Microsoft YaHei"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = RGBColor.from_string("0F766E")

    table = doc.add_table(rows=4, cols=2)
    table.autofit = True
    rows = [
        ("项目类型", "结课大项目 / Agent 系统原型"),
        ("目标用户", "气象领域学生与研究生"),
        ("系统形式", "Python 多智能体工作流 + FastAPI + Elicit 风格前端"),
        ("默认模型", "OpenAI-compatible Chat Completions；model_name=openai/gpt-5.4；token 由用户在前端或环境变量输入"),
    ]
    for i, (k, v) in enumerate(rows):
        set_cell_text(table.cell(i, 0), k, bold=True, color="0F766E")
        set_cell_text(table.cell(i, 1), v)
        set_cell_shading(table.cell(i, 0), "E6F5F2")
        set_cell_shading(table.cell(i, 1), "FFFFFF")

    doc.add_paragraph()
    p = doc.add_paragraph()
    r = p.add_run("摘要")
    r.font.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = RGBColor.from_string("172026")
    doc.add_paragraph(
        "本项目面向气象研究生在科研早期常见的“找什么数据、怎么处理、如何把论文方法迁移到自己问题”痛点，构建 MeteoAgent 多智能体原型。系统以 DecomposerAgent 对自然语言 query 做任务识别、分解和路由，以 DeepResearchAgent 进行文献检索、主题筛选、摘要/PDF 信息抽取和跨论文规律总结，再由 DatasetSearchAgent 验证数据源并联网搜索，ProcessingPlannerAgent 与 CodeAgent 生成数据处理方案、同化/插值示例代码和图表，最终通过 FastAPI 与前端三栏界面逐步展示 trace、报告、数据源、代码与图表。"
    )
    doc.add_paragraph(
        "项目同时从气象家园公开帖子构建 100 条 QA 小 benchmark，既用于回答效果评估，也用于验证流程是否按规划执行。最新实验显示，无联网快速评估在 100 条样本上路由完成率为 100%，平均关键词召回 0.4163；5 条带 DeepResearch 的联网样本路由完成率同为 100%，平均耗时 28.872 秒，主要非阻塞错误来自 Semantic Scholar HTTP 429 限流。"
    )

    doc.add_section(WD_SECTION.NEW_PAGE)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        set_cell_text(hdr[i], h, bold=True, color="FFFFFF")
        set_cell_shading(hdr[i], "0F766E")
    for row_data in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row_data):
            set_cell_text(cells[i], value)
            set_cell_shading(cells[i], "FFFFFF" if len(table.rows) % 2 else "F6F9F8")
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)


def make_charts() -> None:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.spines.right"] = False

    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=180)
    cats = ["Other", "Coding/Plot", "Forecast", "Data", "Extreme/Gamma"]
    vals = [66, 28, 8, 4, 2]
    ax.bar(cats, vals, color=["#0F766E", "#2563EB", "#D97706", "#6D28D9", "#15803D"])
    ax.set_ylabel("records")
    ax.set_title("QA benchmark topic distribution")
    ax.grid(axis="y", alpha=0.18)
    fig.tight_layout()
    fig.savefig(ASSET_DIR / "benchmark_topics.png", transparent=False, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=180)
    labels = ["Keyword recall", "Routing completion", "Dataset invocation", "Code invocation"]
    fast = [41.63, 100.0, 91.0, 39.0]
    full = [41.33, 100.0, 100.0, 40.0]
    x = range(len(labels))
    ax.bar([i - 0.18 for i in x], fast, width=0.36, label="100 fast", color="#0F766E")
    ax.bar([i + 0.18 for i in x], full, width=0.36, label="5 research", color="#6D28D9")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=18, ha="right")
    ax.set_ylim(0, 110)
    ax.set_ylabel("%")
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("Workflow evaluation summary")
    ax.grid(axis="y", alpha=0.18)
    fig.tight_layout()
    fig.savefig(ASSET_DIR / "evaluation_metrics.png", transparent=False, bbox_inches="tight")
    plt.close(fig)


def add_report_body(doc: Document) -> None:
    doc.add_heading("1. 项目背景（需求）", level=1)
    doc.add_paragraph(
        "目标用户是气象领域学生、研究生和刚进入科研任务的初学者。他们通常会在气象家园等论坛发帖，或在搜索引擎、论文库、数据门户之间反复切换。真实问题往往不是“没有资料”，而是资料分散、术语不统一、数据源难判断、下载路径和处理流程脱节。"
    )
    doc.add_paragraph(
        "MeteoAgent 的定位是把自然语言需求转成一条可执行证据链：先理解任务，再调研论文，再验证数据源，最后形成处理步骤、代码和图表。它重点解决自动化数据推荐与形成数据处理方案两个痛点，而不是只生成泛泛的文字回答。"
    )

    doc.add_heading("2. 实验问题与目的", level=1)
    add_table(
        doc,
        ["实验问题", "目的", "对应模块"],
        [
            ["能否识别气象研究任务？", "从 query 中抽取任务类型、变量、区域、时间尺度、目标输出，并决定 agent 路由。", "DecomposerAgent"],
            ["能否把文献转成下游可用线索？", "不止检索论文标题，还要做主题匹配、摘要/PDF 读取、input/output/data/method 抽取和共性总结。", "DeepResearchAgent"],
            ["能否推荐并验证数据源？", "从论文线索、任务需求和联网搜索中给出可下载数据源、数据网站或人工获取入口。", "DatasetSearchAgent"],
            ["能否生成处理方案与代码？", "针对站点转栅格、nudging 同化、Gamma/偏态处理、均极值/指标计算生成 Python demo 和图表。", "ProcessingPlannerAgent / CodeAgent"],
            ["能否用于现场展示？", "让前端逐步展示每个 agent 的输出、文献、数据源、代码和图表，并支持点击 trace。", "FastAPI / Web UI"],
        ],
        widths=[4.0, 8.0, 4.0],
    )

    doc.add_heading("3. 创新点", level=1)
    doc.add_paragraph("（1）小 benchmark：从气象家园公开问题构造 100 条 QA 数据，把 query、answer 和逐步解答作为早期可复现实验材料。")
    doc.add_paragraph("（2）架构：用 Decomposer 动态路由多个 agent，把论坛分析、文献调研、数据源检索、处理规划、代码执行和前端 trace 组织成一个流程。")
    doc.add_paragraph("（3）方向新：现有气象 AI/agent 工作多关注预报、极端天气诊断或大尺度气候发现，本项目聚焦研究生“找数据 + 做处理”的操作型需求。")

    doc.add_heading("4. 项目技术方案", level=1)
    doc.add_heading("4.1 Agent 技术路线", level=2)
    add_table(
        doc,
        ["Agent", "输入", "关键动作", "输出"],
        [
            ["DecomposerAgent", "用户 query + 论坛需求画像", "识别任务类型、意图、变量、区域、时段、目标输出，生成 run_order 与 routing_graph。", "query_requirements / agent_tasks / run_order"],
            ["ForumAnalysisAgent", "爬取与清洗后的论坛 QA", "统计常见问题类型，提取数据下载、代码作图、同化/插值、极值处理等痛点。", "forum_analysis / common_user_needs"],
            ["DeepResearchAgent", "query_requirements", "生成检索 query；调用 OpenAlex、arXiv、Crossref、Semantic Scholar；筛选主题；下载可用 PDF；抽取 IO/data/method；总结跨论文规律。", "matched_papers / paper_io_data / cross_paper_patterns / dataset_hints"],
            ["DatasetSearchAgent", "论文数据线索 + 本地 catalog + 任务需求", "判断数据源是否相关、有价值；联网搜索数据网站；给出可下载入口和人工获取路径。", "validated_datasets / web_dataset_results"],
            ["ProcessingPlannerAgent", "任务类型 + 数据源 + 文献规律", "规划质控、变量单位检查、站点转栅格、同化、Gamma/偏态处理和评估指标。", "processing_plan / evaluation_plan"],
            ["CodeAgent", "处理规划 + demo 数据", "运行 IDW station-to-grid + nudging analysis，输出指标和图表；保留可展示 Python 代码。", "generated_code / metrics / figures"],
            ["ReportAgent", "全部 trace 与 artifacts", "汇总成前端中间报告和最终结论。", "report"],
        ],
        widths=[3.0, 3.0, 7.8, 4.0],
    )

    doc.add_heading("4.2 模型与工具", level=2)
    doc.add_paragraph(
        "LLM 调用统一使用 OpenAI-compatible Chat Completions 格式，endpoint 与 model_name 通过环境变量或前端配置传入。token 不写入仓库，由前端输入或通过环境变量 METEOAGENT_LLM_API_KEY / OPENAI_API_KEY 读取。FastAPI 负责提供普通工作流接口和流式事件接口，前端按 workflow_start、agent_start、agent_progress、agent_done、workflow_done 事件逐步刷新。"
    )
    doc.add_paragraph(
        "联网检索侧使用 OpenAlex、arXiv、Crossref 与 Semantic Scholar。OpenAlex 可使用用户提供的 API key；arXiv 不需要 key；Crossref 使用 polite mailto；Semantic Scholar 可匿名调用但容易触发 429 限流，因此系统将该类问题记录为非阻塞 process error。"
    )

    doc.add_heading("5. 实验数据", level=1)
    doc.add_paragraph(
        "数据来自气象家园公开帖子。实验先单独运行爬虫与 QA 构造脚本，再将问题作为 query，将最终回答与可解析逐步解答合并为 answer。当前 benchmark 包含 100 条记录，平均 query 长度 252.5 字符，平均 answer 长度 670.5 字符，其中 52 条包含逐步解答。"
    )
    doc.add_picture(str(ASSET_DIR / "benchmark_topics.png"), width=Inches(6.3))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("图 1  QA benchmark 主题分布。编码作图类问题较多，说明前端展示与 CodeAgent 有实际需求；其他类占比高，也提示后续需要更精细的主题标注。")

    doc.add_heading("6. 相关工作与差异化", level=1)
    add_table(
        doc,
        ["工作", "主要目标", "与本项目差异"],
        [
            ["Zephyrus: An Agentic Framework for Weather Science", "把 LLM agent 与 WeatherBench 2、地理查询、预报、气候模拟等工具连接，构建通用 weather science agent。", "更偏通用天气科学环境和 benchmark；本项目更偏论坛式需求、数据源推荐和处理方案生成。"],
            ["HVR-Met", "用 Hypothesis-Verification-Replaning agentic system 做极端天气诊断，强调假设、验证、重规划闭环。", "更偏极端天气成因/诊断；本项目强调论文数据线索、数据门户和处理代码的落地。"],
            ["A Self-Evolving AI Agent System for Climate Science / EarthLink", "面向气候科学 copilot，整合规划、代码执行、数据分析和物理推理，目标是大尺度科学发现。", "更偏科学发现与多圈层知识整合；本项目聚焦学生日常数据获取与处理流程。"],
            ["WeatherBench 2 / ClimaX", "提供数据驱动天气模型 benchmark 或天气气候 foundation model。", "它们不是自然语言 agent，也不解决论坛问题到数据处理方案的端到端流程。"],
        ],
        widths=[5.2, 6.5, 6.0],
    )

    doc.add_heading("7. 实验评估标准", level=1)
    doc.add_paragraph("评估分为两类：效果评估和过程评估。效果评估使用 benchmark gold answer 与系统最终报告/trace 的关键词召回，作为早期可复现弱指标；过程评估关注是否完成 Decomposer 规划的 expected_agents、每类 agent 的调用率、平均耗时和 process error。")
    add_table(
        doc,
        ["指标", "定义", "解释"],
        [
            ["Keyword recall", "gold answer/steps 中高频关键词在 prediction 中的覆盖率。", "粗粒度衡量回答是否覆盖论坛答案中的关键信息。"],
            ["Routing completion", "实际 trace 覆盖 Decomposer planned run_order 的比例。", "衡量流程编排是否按任务规划执行。"],
            ["Agent invocation", "各 agent 在样本中被调用的比例。", "反映动态路由，而不是固定成功/失败。"],
            ["Latency", "单条样本从 run_workflow 到输出完成的耗时。", "区分快速无联网模式与 DeepResearch 联网模式。"],
            ["Process errors", "API 限流、下载失败等被记录但不使流程崩溃的错误。", "用于定位下一步工程改进。"],
        ],
        widths=[4.0, 8.0, 5.0],
    )

    doc.add_heading("8. 实验结果", level=1)
    rows = [
        ["无联网快速评估", str(FAST["evaluated"]), f'{FAST["avg_keyword_recall"]:.4f}', f'{FAST["avg_latency_seconds"]:.3f}s', f'{FAST["avg_routing_completion_rate"]*100:.1f}%', str(FAST["total_process_errors"])],
        ["带 DeepResearch 联网样本", str(FULL["evaluated"]), f'{FULL["avg_keyword_recall"]:.4f}', f'{FULL["avg_latency_seconds"]:.3f}s', f'{FULL["avg_routing_completion_rate"]*100:.1f}%', str(FULL["total_process_errors"])],
    ]
    add_table(doc, ["实验设置", "样本数", "平均关键词召回", "平均耗时", "路由完成率", "过程错误数"], rows, widths=[4.2, 2.0, 3.2, 2.5, 2.5, 2.3])
    doc.add_picture(str(ASSET_DIR / "evaluation_metrics.png"), width=Inches(6.3))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(
        "结果显示，动态路由完成率在两组实验中均为 100%。无联网快速模式主要验证分解、论坛画像、数据源/处理规划和报告生成；带 DeepResearch 的联网模式可完成文献调研和数据线索抽取，但 Semantic Scholar 匿名调用出现 HTTP 429 限流。CodeAgent 调用率为 39%/40%，这是 Decomposer 根据 query 是否需要代码执行的路由结果，不应按固定 agent 成功率理解。"
    )
    doc.add_picture(str(ASSET_DIR / "assimilated_field.png"), width=Inches(6.8))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("图 2  CodeAgent 示例输出：Background、IDW observation grid 与 Nudging analysis，用于现场展示站点转栅格和同化处理能力。")

    doc.add_heading("9. 前端与展示流程", level=1)
    doc.add_paragraph(
        "前端采用 Elicit 风格三栏：左侧 trace，中央 report，右侧 evidence。用户输入一个新问题后，FastAPI 启动工作流并通过 streaming endpoint 推送事件。左侧每个 agent 节点可点击查看该 agent 输出；中间报告会随着 DeepResearch、DatasetSearch、ProcessingPlanner、CodeAgent 的完成逐步更新；右侧按文献、数据源、代码和图表分栏展示 evidence。"
    )

    doc.add_heading("10. 未来改进", level=1)
    doc.add_paragraph("（1）加入打断功能：用户看到中间结果后可以中止当前流程，要求系统按新约束重新分解和路由。")
    doc.add_paragraph("（2）加入 sub-session 功能：主流程运行时，如果用户对某个概念或数据源不理解，可以打开一个不影响主 trace 的子会话追问。")
    doc.add_paragraph("（3）增强评估：加入人工评分、数据可下载性检查、代码单元测试、同化指标对比，以及更高质量的论坛编码清洗与主题标注。")
    doc.add_paragraph("（4）扩展科学发现：当文献和数据源积累更多后，可在多论文共性、区域异常指标、数据集选择偏差等方向挖掘初步科学发现。")

    doc.add_heading("参考资料", level=1)
    refs = [
        "Zephyrus: An Agentic Framework for Weather Science. https://arxiv.org/abs/2510.04017",
        "HVR-Met: A Hypothesis-Verification-Replaning Agentic System for Extreme Weather Diagnosis. https://arxiv.org/abs/2603.01121",
        "A Self-Evolving AI Agent System for Climate Science. https://arxiv.org/abs/2507.17311",
        "WeatherBench 2: A benchmark for the next generation of data-driven global weather models. https://arxiv.org/abs/2308.15560",
        "ClimaX: A foundation model for weather and climate. https://arxiv.org/abs/2301.10343",
        "OpenAlex API documentation. https://docs.openalex.org/how-to-use-the-api/api-overview",
        "arXiv API user manual. https://info.arxiv.org/help/api/user-manual.html",
        "Crossref REST API tips. https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/",
        "Semantic Scholar Graph API. https://api.semanticscholar.org/api-docs/graph",
    ]
    for ref in refs:
        doc.add_paragraph(ref, style=None)


def main() -> None:
    make_charts()
    doc = Document()
    style_doc(doc)
    add_title(doc)
    add_report_body(doc)
    DOCX_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(DOCX_PATH)
    print(DOCX_PATH)


if __name__ == "__main__":
    main()
