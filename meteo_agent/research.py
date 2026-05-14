from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
import os
import hashlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from html import unescape
from pathlib import Path
from typing import Any

import requests

from .llm import ChatCompletionsClient


LITERATURE_TIMEOUT = 8
DEFAULT_CROSSREF_MAILTO = os.getenv("METEOAGENT_CROSSREF_MAILTO", "researcher@example.com")
RESEARCH_USER_AGENT = f"MeteoAgentCourseProject/0.1 (mailto:{DEFAULT_CROSSREF_MAILTO})"
DATASET_TERMS = [
    "ERA5",
    "GFS",
    "CMIP6",
    "CMIP5",
    "WRF",
    "CHIRPS",
    "TRMM",
    "GPM",
    "IMERG",
    "NASA POWER",
    "NOAA",
    "NCEP",
    "MERRA",
    "MERRA-2",
    "CMA",
    "station observations",
]
METHOD_TERMS = [
    "data assimilation",
    "nudging",
    "3DVAR",
    "4DVAR",
    "EnKF",
    "bias correction",
    "downscaling",
    "interpolation",
    "IDW",
    "Kriging",
    "Gamma distribution",
    "SPI",
    "machine learning",
    "deep learning",
]
VARIABLE_TERMS = [
    "precipitation",
    "rainfall",
    "temperature",
    "wind",
    "humidity",
    "pressure",
    "soil moisture",
    "evapotranspiration",
    "drought",
]


@dataclass
class LiteraturePaper:
    title: str
    year: int | None
    venue: str
    authors: list[str]
    abstract: str
    url: str
    source: str
    citation_count: int | None = None
    doi: str = ""
    datasets: list[str] | None = None
    methods: list[str] | None = None
    pdf_url: str = ""
    relevance_score: float = 0.0
    relevance_reason: str = ""
    fulltext_available: bool = False
    pdf_path: str = ""
    input_output_data: dict | None = None


def paper_preview(paper: LiteraturePaper) -> dict:
    return {
        "title": paper.title,
        "year": paper.year,
        "venue": paper.venue,
        "authors": paper.authors[:4],
        "abstract": (paper.abstract or "")[:420],
        "url": paper.url,
        "source": paper.source,
        "citation_count": paper.citation_count,
        "datasets": paper.datasets or [],
        "methods": paper.methods or [],
        "pdf_url": paper.pdf_url,
        "relevance_score": paper.relevance_score,
        "relevance_reason": paper.relevance_reason,
        "fulltext_available": paper.fulltext_available,
        "pdf_path": paper.pdf_path,
        "input_output_data": paper.input_output_data,
    }


def normalize_terms(value) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, dict):
        preferred = []
        for key in ["name", "dataset", "method", "variable", "output", "title", "source", "value"]:
            if value.get(key):
                preferred.append(value.get(key))
        values = preferred or list(value.values())
    elif isinstance(value, (list, tuple, set)):
        values = list(value)
    else:
        values = [value]

    normalized: list[str] = []
    for item in values:
        if item is None or item == "":
            continue
        if isinstance(item, dict):
            normalized.extend(normalize_terms(item))
        elif isinstance(item, (list, tuple, set)):
            normalized.extend(normalize_terms(list(item)))
        else:
            text = str(item).strip()
            if text:
                normalized.append(text)
    return list(dict.fromkeys(normalized))


@dataclass
class ResearchApiConfig:
    openalex_api_key: str = ""
    crossref_mailto: str = DEFAULT_CROSSREF_MAILTO
    semantic_scholar_api_key: str = ""
    trust_env_proxy: bool = False

    @classmethod
    def from_env(cls) -> "ResearchApiConfig":
        return cls(
            openalex_api_key=os.getenv("OPENALEX_API_KEY", "").strip(),
            crossref_mailto=os.getenv("METEOAGENT_CROSSREF_MAILTO", os.getenv("CROSSREF_MAILTO", DEFAULT_CROSSREF_MAILTO)).strip()
            or DEFAULT_CROSSREF_MAILTO,
            semantic_scholar_api_key=os.getenv("SEMANTIC_SCHOLAR_API_KEY", "").strip(),
            trust_env_proxy=os.getenv("METEOAGENT_TRUST_ENV_PROXY", "").strip() in {"1", "true", "TRUE", "yes"},
        )


def research_session(config: ResearchApiConfig) -> requests.Session:
    session = requests.Session()
    session.trust_env = config.trust_env_proxy
    session.headers.update(
        {
            "User-Agent": f"MeteoAgentCourseProject/0.1 (mailto:{config.crossref_mailto})",
            "Accept": "application/json",
        }
    )
    return session


def response_json(response: requests.Response) -> dict:
    try:
        response.raise_for_status()
    except requests.HTTPError as exc:
        body = response.text[:500].replace("\n", " ")
        raise RuntimeError(f"HTTP {response.status_code} from {response.url}: {body}") from exc
    return response.json()


def fallback_research_queries(user_query: str, max_queries: int = 3) -> list[str]:
    query = user_query.lower()
    parts = ["meteorology", "climate"]
    if any(k in user_query for k in ["降水", "precip", "rain"]):
        parts.append("precipitation")
    if any(k in user_query for k in ["预报", "forecast"]):
        parts.append("forecast correction")
    if any(k in user_query for k in ["同化", "订正", "站点", "栅格", "assimilation"]):
        parts.append("station observation data assimilation gridded analysis")
    if any(k in user_query for k in ["降尺度", "downscaling"]):
        parts.append("statistical downscaling")
    if any(k in user_query for k in ["多模式", "CMIP", "情景", "集合"]):
        parts.append("CMIP6 multi model ensemble")
    if any(k in user_query for k in ["Gamma", "偏态", "长尾", "SPI", "SPEI"]):
        parts.append("Gamma distribution precipitation SPI")
    if "华北" in user_query or "China" in query:
        parts.append("China North China")

    primary = " ".join(dict.fromkeys(parts))
    queries = [
        primary,
        "ERA5 GFS station precipitation bias correction data assimilation",
        "station precipitation interpolation gridded analysis IDW Kriging",
    ]
    return list(dict.fromkeys(queries))[:max_queries]


def generate_research_queries(user_query: str, llm: ChatCompletionsClient | None = None) -> dict:
    fallback = {
        "queries": fallback_research_queries(user_query),
        "rationale": "规则生成检索式：抽取变量、任务、区域和方法关键词。",
    }
    if llm is None:
        return fallback

    return llm.complete_json(
        system=(
            "You are a meteorology literature search planner. "
            "Return JSON only with keys: queries (array of 3 concise English scholarly search queries), "
            "rationale (short Chinese explanation), keywords (array)."
        ),
        user=f"User research task: {user_query}",
        fallback=fallback,
    )


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        value = " ".join(str(v) for v in value if v)
    text = unescape(str(value))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _extract_terms(text: str, terms: list[str]) -> list[str]:
    lowered = text.lower()
    found = []
    for term in terms:
        if term.lower() in lowered:
            found.append(term)
    return list(dict.fromkeys(found))


def _openalex_abstract(inverted_index: dict | None) -> str:
    if not inverted_index:
        return ""
    positions: list[tuple[int, str]] = []
    for word, locs in inverted_index.items():
        for loc in locs:
            positions.append((int(loc), word))
    return " ".join(word for _, word in sorted(positions))


def search_openalex(query: str, limit: int, config: ResearchApiConfig) -> tuple[list[LiteraturePaper], str | None]:
    session = research_session(config)
    params = {"search": query, "per-page": limit}
    if config.openalex_api_key:
        params["api_key"] = config.openalex_api_key
    try:
        data = response_json(session.get("https://api.openalex.org/works", params=params, timeout=LITERATURE_TIMEOUT))
        papers = []
        for item in data.get("results", []):
            authors = [a.get("author", {}).get("display_name", "") for a in item.get("authorships", [])[:6]]
            abstract = _clean_text(_openalex_abstract(item.get("abstract_inverted_index")))
            title = _clean_text(item.get("title"))
            blob = f"{title} {abstract}"
            primary_location = item.get("primary_location") or {}
            pdf_url = primary_location.get("pdf_url") or ""
            papers.append(
                LiteraturePaper(
                    title=title,
                    year=item.get("publication_year"),
                    venue=_clean_text(primary_location.get("source", {}).get("display_name")),
                    authors=[a for a in authors if a],
                    abstract=abstract[:1200],
                    url=item.get("doi") or item.get("id") or "",
                    source="OpenAlex",
                    citation_count=item.get("cited_by_count"),
                    doi=(item.get("doi") or "").replace("https://doi.org/", ""),
                    datasets=_extract_terms(blob, DATASET_TERMS),
                    methods=_extract_terms(blob, METHOD_TERMS),
                    pdf_url=pdf_url,
                )
            )
        return papers, None
    except Exception as exc:
        return [], str(exc)


def search_crossref(query: str, limit: int, config: ResearchApiConfig) -> tuple[list[LiteraturePaper], str | None]:
    session = research_session(config)
    params = {
        "query": query,
        "rows": limit,
        "mailto": config.crossref_mailto,
        "select": "DOI,title,author,container-title,published-print,published-online,published,URL,abstract,is-referenced-by-count",
    }
    try:
        data = response_json(session.get("https://api.crossref.org/works", params=params, timeout=LITERATURE_TIMEOUT))
        papers = []
        for item in data.get("message", {}).get("items", []):
            author_items = item.get("author") or []
            authors = [
                " ".join(part for part in [a.get("given", ""), a.get("family", "")] if part).strip()
                for a in author_items[:6]
            ]
            published = item.get("published-print") or item.get("published-online") or item.get("published") or {}
            date_parts = published.get("date-parts") or [[]]
            year = date_parts[0][0] if date_parts and date_parts[0] else None
            title = _clean_text(item.get("title"))
            abstract = _clean_text(item.get("abstract"))
            blob = f"{title} {abstract}"
            papers.append(
                LiteraturePaper(
                    title=title,
                    year=year,
                    venue=_clean_text(item.get("container-title")),
                    authors=[a for a in authors if a],
                    abstract=abstract[:1200],
                    url=item.get("URL") or "",
                    source="Crossref",
                    citation_count=item.get("is-referenced-by-count"),
                    doi=item.get("DOI") or "",
                    datasets=_extract_terms(blob, DATASET_TERMS),
                    methods=_extract_terms(blob, METHOD_TERMS),
                    pdf_url="",
                )
            )
        return papers, None
    except Exception as exc:
        return [], str(exc)


def search_semantic_scholar(query: str, limit: int, config: ResearchApiConfig) -> tuple[list[LiteraturePaper], str | None]:
    session = research_session(config)
    fields = "title,abstract,year,authors,venue,url,citationCount,externalIds,openAccessPdf"
    headers = {}
    if config.semantic_scholar_api_key:
        headers["x-api-key"] = config.semantic_scholar_api_key
    params = {"query": query, "limit": limit, "fields": fields}
    try:
        data = response_json(
            session.get(
                "https://api.semanticscholar.org/graph/v1/paper/search",
                params=params,
                headers=headers,
                timeout=LITERATURE_TIMEOUT,
            )
        )
        papers = []
        for item in data.get("data", []):
            authors = [a.get("name", "") for a in item.get("authors", [])[:6]]
            title = _clean_text(item.get("title"))
            abstract = _clean_text(item.get("abstract"))
            blob = f"{title} {abstract}"
            external = item.get("externalIds") or {}
            pdf_url = (item.get("openAccessPdf") or {}).get("url") or ""
            papers.append(
                LiteraturePaper(
                    title=title,
                    year=item.get("year"),
                    venue=_clean_text(item.get("venue")),
                    authors=[a for a in authors if a],
                    abstract=abstract[:1200],
                    url=item.get("url") or pdf_url,
                    source="Semantic Scholar",
                    citation_count=item.get("citationCount"),
                    doi=external.get("DOI") or "",
                    datasets=_extract_terms(blob, DATASET_TERMS),
                    methods=_extract_terms(blob, METHOD_TERMS),
                    pdf_url=pdf_url,
                )
            )
        return papers, None
    except Exception as exc:
        return [], str(exc)


def search_arxiv(query: str, limit: int, config: ResearchApiConfig) -> tuple[list[LiteraturePaper], str | None]:
    session = research_session(config)
    params = {
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": limit,
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    try:
        response = session.get("http://export.arxiv.org/api/query", params=params, timeout=LITERATURE_TIMEOUT)
        response.raise_for_status()
        root = ET.fromstring(response.text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        papers = []
        for entry in root.findall("atom:entry", ns):
            title = _clean_text(entry.findtext("atom:title", default="", namespaces=ns))
            abstract = _clean_text(entry.findtext("atom:summary", default="", namespaces=ns))
            year = None
            published = entry.findtext("atom:published", default="", namespaces=ns)
            if published[:4].isdigit():
                year = int(published[:4])
            authors = [a.findtext("atom:name", default="", namespaces=ns) for a in entry.findall("atom:author", ns)[:6]]
            blob = f"{title} {abstract}"
            pdf_url = ""
            for link in entry.findall("atom:link", ns):
                if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                    pdf_url = link.attrib.get("href", "")
                    break
            papers.append(
                LiteraturePaper(
                    title=title,
                    year=year,
                    venue="arXiv",
                    authors=[a for a in authors if a],
                    abstract=abstract[:1200],
                    url=entry.findtext("atom:id", default="", namespaces=ns),
                    source="arXiv",
                    citation_count=None,
                    datasets=_extract_terms(blob, DATASET_TERMS),
                    methods=_extract_terms(blob, METHOD_TERMS),
                    pdf_url=pdf_url,
                )
            )
        return papers, None
    except Exception as exc:
        return [], str(exc)


def dedupe_papers(papers: list[LiteraturePaper]) -> list[LiteraturePaper]:
    seen = set()
    result = []
    for paper in papers:
        key = paper.doi.lower().strip() if paper.doi else re.sub(r"\W+", "", paper.title.lower())[:90]
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(paper)
    result.sort(key=lambda p: (p.citation_count is not None, p.citation_count or 0, p.year or 0), reverse=True)
    return result


def relevance_score(user_query: str, paper: LiteraturePaper) -> tuple[float, str]:
    generic = {"meteorology", "climate", "analysis", "data", "field", "result", "study"}
    query_terms = set(re.findall(r"[a-zA-Z0-9]+", " ".join(fallback_research_queries(user_query)).lower())) - generic
    dataset_hits = normalize_terms(paper.datasets)
    method_hits = normalize_terms(paper.methods)
    paper_text = f"{paper.title} {paper.abstract} {' '.join(dataset_hits)} {' '.join(method_hits)}".lower()
    hits = sorted(term for term in query_terms if len(term) >= 4 and term in paper_text)
    score = min(1.0, 0.06 * len(hits) + 0.1 * len(dataset_hits) + 0.08 * len(method_hits))
    reason_parts = []
    if hits:
        reason_parts.append("query terms: " + ", ".join(hits[:8]))
    if dataset_hits:
        reason_parts.append("datasets: " + ", ".join(dataset_hits[:6]))
    if method_hits:
        reason_parts.append("methods: " + ", ".join(method_hits[:6]))

    if any(k in user_query for k in ["华北", "中国", "China", "North China"]):
        if not any(k in paper_text for k in ["china", "north china", "chinese", "华北", "中国"]):
            score = min(score * 0.6, 0.45)
            reason_parts.append("region not explicit")

    if "arctic" in paper_text or "sea ice" in paper_text:
        if not any(k in user_query.lower() for k in ["arctic", "sea ice", "polar"]):
            score = min(score, 0.18)
            reason_parts.append("off-topic region")

    if any(k in user_query for k in ["同化", "订正", "预报", "assimilation", "correction", "forecast"]):
        if not any(k in paper_text for k in ["assimilation", "correction", "bias", "forecast", "prediction", "nudging"]):
            score *= 0.75
            reason_parts.append("task method not explicit")

    return round(score, 3), "; ".join(reason_parts) or "low lexical overlap"


def stable_pdf_name(paper: LiteraturePaper) -> str:
    source = paper.doi or paper.url or paper.title
    digest = hashlib.sha1(source.encode("utf-8", errors="ignore")).hexdigest()[:12]
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", paper.title.lower()).strip("-")[:60] or "paper"
    return f"{slug}-{digest}.pdf"


def download_pdf(paper: LiteraturePaper, config: ResearchApiConfig, download_dir: Path) -> tuple[str, str | None]:
    if not paper.pdf_url:
        return "", "no open PDF URL"
    download_dir.mkdir(parents=True, exist_ok=True)
    path = download_dir / stable_pdf_name(paper)
    if path.exists() and path.stat().st_size > 1024:
        return str(path), None
    session = research_session(config)
    session.headers.update({"Accept": "application/pdf,*/*"})
    try:
        response = session.get(paper.pdf_url, timeout=10, allow_redirects=True)
        response.raise_for_status()
        content = response.content
        content_type = response.headers.get("content-type", "").lower()
        if b"%PDF" not in content[:1024] and "pdf" not in content_type:
            return "", f"PDF URL did not return a PDF: {content_type or 'unknown content type'}"
        path.write_bytes(content)
        return str(path), None
    except Exception as exc:
        return "", str(exc)


def extract_pdf_text(path: str, max_pages: int = 8, max_chars: int = 18000) -> tuple[str, str | None]:
    try:
        from pypdf import PdfReader

        reader = PdfReader(path)
        texts = []
        for page in reader.pages[:max_pages]:
            texts.append(page.extract_text() or "")
            if sum(len(t) for t in texts) >= max_chars:
                break
        return "\n".join(texts)[:max_chars], None
    except Exception as exc:
        return "", str(exc)


def rule_extract_io_data(paper: LiteraturePaper, fulltext: str = "") -> dict:
    text = f"{paper.title} {paper.abstract} {fulltext[:8000]}"
    datasets = _extract_terms(text, DATASET_TERMS)
    methods = _extract_terms(text, METHOD_TERMS)
    variables = _extract_terms(text, VARIABLE_TERMS)
    lowered = text.lower()

    outputs = []
    if "forecast" in lowered or "prediction" in lowered:
        outputs.append("forecast/prediction result")
    if "bias correction" in lowered or "correction" in lowered:
        outputs.append("bias-corrected field")
    if "downscal" in lowered:
        outputs.append("downscaled high-resolution field")
    if "gridded" in lowered or "interpolation" in lowered or "kriging" in lowered:
        outputs.append("gridded analysis field")
    if "assimilation" in lowered or "nudging" in lowered:
        outputs.append("analysis field after assimilation")

    return {
        "matched": paper.relevance_score >= 0.25,
        "input_data": datasets or ["not explicit in abstract/fulltext excerpt"],
        "output_data": outputs or ["not explicit in abstract/fulltext excerpt"],
        "data_sources": datasets,
        "variables": variables,
        "methods": methods,
        "study_area": "China/North China" if any(k in lowered for k in ["china", "north china", "华北"]) else "not explicit",
        "evidence_level": "fulltext" if fulltext else "metadata/abstract",
    }


def llm_extract_io_data(
    paper: LiteraturePaper,
    fulltext: str,
    llm: ChatCompletionsClient | None,
    fallback: dict,
) -> dict:
    if llm is None or not llm.available:
        return fallback
    excerpt = f"Title: {paper.title}\nAbstract: {paper.abstract}\nFulltext excerpt:\n{fulltext[:12000]}"
    return llm.complete_json(
        system=(
            "You are a meteorology paper analysis agent. Return JSON only. "
            "Extract whether the paper matches the user's theme, input data, output data, datasets, "
            "variables, methods, study area, and concise evidence."
        ),
        user=excerpt,
        fallback=fallback,
    )


def enrich_relevant_papers(
    user_query: str,
    papers: list[LiteraturePaper],
    config: ResearchApiConfig,
    llm: ChatCompletionsClient | None,
    download_dir: Path | None,
    max_pdf_downloads: int = 2,
) -> tuple[list[LiteraturePaper], dict[str, list[str]]]:
    errors: dict[str, list[str]] = {}
    for paper in papers:
        score, reason = relevance_score(user_query, paper)
        paper.relevance_score = score
        paper.relevance_reason = reason

    ranked = sorted(papers, key=lambda p: (p.relevance_score, p.citation_count or 0, p.year or 0), reverse=True)
    selected = [paper for paper in ranked if paper.relevance_score >= 0.25][:10]

    downloaded = 0
    for paper in selected:
        fulltext = ""
        if download_dir and paper.pdf_url and paper.relevance_score >= 0.45 and downloaded < max_pdf_downloads:
            pdf_path, error = download_pdf(paper, config, download_dir)
            if error:
                errors.setdefault("pdf_download", []).append(f"{paper.title}: {error}")
            elif pdf_path:
                paper.pdf_path = pdf_path
                text, text_error = extract_pdf_text(pdf_path)
                if text_error:
                    errors.setdefault("pdf_text", []).append(f"{paper.title}: {text_error}")
                else:
                    fulltext = text
                    paper.fulltext_available = bool(text.strip())
                downloaded += 1

        fallback = rule_extract_io_data(paper, fulltext=fulltext)
        paper.input_output_data = llm_extract_io_data(paper, fulltext, llm, fallback)

    return selected or ranked[:10], errors


def mine_cross_paper_patterns(papers: list[LiteraturePaper]) -> dict:
    dataset_counts: dict[str, int] = {}
    method_counts: dict[str, int] = {}
    variable_counts: dict[str, int] = {}
    output_counts: dict[str, int] = {}
    dataset_hints: list[dict] = []

    for paper in papers:
        io = paper.input_output_data or {}
        datasets = normalize_terms(paper.datasets) + normalize_terms(io.get("data_sources", []))
        methods = normalize_terms(paper.methods) + normalize_terms(io.get("methods", []))
        variables = normalize_terms(io.get("variables", []))
        outputs = normalize_terms(io.get("output_data", []))
        for dataset in set(datasets):
            dataset_counts[dataset] = dataset_counts.get(dataset, 0) + 1
        for method in set(methods):
            method_counts[method] = method_counts.get(method, 0) + 1
        for variable in set(variables):
            variable_counts[variable] = variable_counts.get(variable, 0) + 1
        for output in set(outputs):
            output_counts[output] = output_counts.get(output, 0) + 1

        for dataset in set(datasets):
            dataset_hints.append(
                {
                    "dataset": dataset,
                    "paper_title": paper.title,
                    "paper_url": paper.url,
                    "pdf_url": paper.pdf_url,
                    "evidence_level": io.get("evidence_level", "metadata/abstract"),
                    "relevance_score": paper.relevance_score,
                    "methods": methods,
                    "outputs": outputs,
                }
            )

    common_findings = []
    if dataset_counts:
        top_dataset = max(dataset_counts, key=dataset_counts.get)
        common_findings.append(f"{top_dataset} 是多篇论文反复出现的数据源，应优先验证可获得性。")
    if method_counts:
        top_method = max(method_counts, key=method_counts.get)
        common_findings.append(f"{top_method} 是高频处理方法，可作为处理规划的候选方法。")
    if output_counts:
        top_output = max(output_counts, key=output_counts.get)
        common_findings.append(f"论文常见输出是 {top_output}，后续 CodeAgent 可围绕该产物设计 demo。")

    return {
        "common_datasets": sorted(dataset_counts.items(), key=lambda x: x[1], reverse=True),
        "common_methods": sorted(method_counts.items(), key=lambda x: x[1], reverse=True),
        "common_variables": sorted(variable_counts.items(), key=lambda x: x[1], reverse=True),
        "common_outputs": sorted(output_counts.items(), key=lambda x: x[1], reverse=True),
        "common_findings": common_findings,
        "dataset_hints_for_search": dataset_hints[:20],
    }


def run_deep_research(
    user_query: str,
    llm: ChatCompletionsClient | None = None,
    api_config: ResearchApiConfig | None = None,
    download_dir: Path | None = None,
    per_source_limit: int = 4,
    max_queries: int = 2,
    progress_callback=None,
) -> dict:
    api_config = api_config or ResearchApiConfig.from_env()
    progress_state: dict[str, Any] = {
        "status": "running",
        "message": "DeepResearch 正在准备文献检索",
        "query_plan": {},
        "queries": [],
        "api_sources": ["OpenAlex", "Crossref", "Semantic Scholar", "arXiv"],
        "source_status": {},
        "candidate_papers": [],
        "papers": [],
        "screening": {},
        "errors": {},
    }

    def progress(stage: str, payload: dict) -> None:
        if progress_callback:
            for key, value in payload.items():
                progress_state[key] = value
            progress_callback(stage, dict(progress_state, stage=stage))

    query_plan = generate_research_queries(user_query, llm=llm)
    queries = [q for q in query_plan.get("queries", []) if isinstance(q, str) and q.strip()]
    queries = list(dict.fromkeys(queries))[:max_queries] or fallback_research_queries(user_query, max_queries=max_queries)
    progress(
        "queries_generated",
        {
            "message": "已生成文献检索 query",
            "query_plan": query_plan,
            "queries": queries,
        },
    )

    all_papers: list[LiteraturePaper] = []
    errors: dict[str, list[str]] = {}
    source_functions = {
        "OpenAlex": search_openalex,
        "Crossref": search_crossref,
        "Semantic Scholar": search_semantic_scholar,
    }

    jobs = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        for query in queries:
            for source, func in source_functions.items():
                jobs.append((query, source, executor.submit(func, query, per_source_limit, api_config)))
                time.sleep(0.03)

        for query, source, future in jobs:
            try:
                papers, error = future.result()
            except Exception as exc:
                papers, error = [], str(exc)
            if error:
                errors.setdefault(source, []).append(f"{query}: {error}")
            all_papers.extend(papers)
            source_status = dict(progress_state.get("source_status", {}))
            source_status[f"{source}:{query[:80]}"] = {
                "source": source,
                "query": query,
                "returned": len(papers),
                "error": bool(error),
            }
            progress(
                "literature_api_result",
                {
                    "message": f"{source} 返回 {len(papers)} 篇候选论文",
                    "source": source,
                    "query": query,
                    "raw_papers": len(all_papers),
                    "source_status": source_status,
                    "candidate_papers": [paper_preview(paper) for paper in dedupe_papers(all_papers)[:12]],
                    "errors": errors,
                },
            )

    # arXiv asks clients to avoid rapid repeated calls, so keep it out of the
    # parallel pool and use only the strongest query for the live demo path.
    if queries:
        papers, error = search_arxiv(queries[0], per_source_limit, api_config)
        if error:
            errors.setdefault("arXiv", []).append(f"{queries[0]}: {error}")
        all_papers.extend(papers)
        source_status = dict(progress_state.get("source_status", {}))
        source_status[f"arXiv:{queries[0][:80]}"] = {
            "source": "arXiv",
            "query": queries[0],
            "returned": len(papers),
            "error": bool(error),
        }
        progress(
            "literature_api_result",
            {
                "message": f"arXiv 返回 {len(papers)} 篇候选论文",
                "source": "arXiv",
                "query": queries[0],
                "raw_papers": len(all_papers),
                "source_status": source_status,
                "candidate_papers": [paper_preview(paper) for paper in dedupe_papers(all_papers)[:12]],
                "errors": errors,
            },
        )

    raw_papers = dedupe_papers(all_papers)[:20]
    progress(
        "papers_screening_started",
        {
            "message": "候选论文去重完成，开始做主题匹配与输入/输出/data 抽取",
            "screening": {"raw_papers": len(all_papers), "deduped_papers": len(raw_papers)},
            "candidate_papers": [paper_preview(paper) for paper in raw_papers[:12]],
            "errors": errors,
        },
    )
    papers, enrichment_errors = enrich_relevant_papers(user_query, raw_papers, api_config, llm, download_dir=download_dir)
    papers = papers[:12]
    for source, values in enrichment_errors.items():
        errors.setdefault(source, []).extend(values)
    progress(
        "input_output_data_extracted",
        {
            "message": "已完成主题筛选，并抽取论文输入、输出和数据来源",
            "screening": {
                "raw_papers": len(all_papers),
                "deduped_papers": len(raw_papers),
                "theme_matched_papers": len(papers),
                "pdf_downloaded": sum(1 for paper in papers if paper.pdf_path),
                "fulltext_analyzed": sum(1 for paper in papers if paper.fulltext_available),
            },
            "papers": [paper_preview(paper) for paper in papers[:8]],
            "errors": errors,
        },
    )

    dataset_counts: dict[str, int] = {}
    method_counts: dict[str, int] = {}
    input_output_summaries = []
    for paper in papers:
        for dataset in normalize_terms(paper.datasets):
            dataset_counts[dataset] = dataset_counts.get(dataset, 0) + 1
        for method in normalize_terms(paper.methods):
            method_counts[method] = method_counts.get(method, 0) + 1
        if paper.input_output_data:
            for dataset in normalize_terms(paper.input_output_data.get("data_sources", [])):
                dataset_counts[dataset] = dataset_counts.get(dataset, 0) + 1
            for method in normalize_terms(paper.input_output_data.get("methods", [])):
                method_counts[method] = method_counts.get(method, 0) + 1
            input_output_summaries.append(
                {
                    "title": paper.title,
                    "source": paper.source,
                    "relevance_score": paper.relevance_score,
                    "fulltext_available": paper.fulltext_available,
                    "pdf_downloaded": bool(paper.pdf_path),
                    "input_output_data": paper.input_output_data,
                }
            )

    cross_paper_patterns = mine_cross_paper_patterns(papers)

    return {
        "query_plan": query_plan,
        "queries": queries,
        "screening": {
            "raw_papers": len(all_papers),
            "deduped_papers": len(raw_papers),
            "theme_matched_papers": len(papers),
            "pdf_downloaded": sum(1 for paper in papers if paper.pdf_path),
            "fulltext_analyzed": sum(1 for paper in papers if paper.fulltext_available),
        },
        "papers": [asdict(paper) for paper in papers],
        "input_output_summaries": input_output_summaries,
        "cross_paper_patterns": cross_paper_patterns,
        "dataset_mentions": sorted(dataset_counts.items(), key=lambda x: x[1], reverse=True),
        "method_mentions": sorted(method_counts.items(), key=lambda x: x[1], reverse=True),
        "errors": errors,
        "api_sources": list(source_functions) + ["arXiv"],
        "api_config": {
            "openalex_api_key": "provided" if api_config.openalex_api_key else "missing",
            "crossref_mailto": "provided" if api_config.crossref_mailto else "missing",
            "semantic_scholar_api_key": "provided" if api_config.semantic_scholar_api_key else "missing",
            "trust_env_proxy": api_config.trust_env_proxy,
        },
    }
