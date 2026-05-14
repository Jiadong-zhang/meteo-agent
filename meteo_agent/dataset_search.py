from __future__ import annotations

import re
from dataclasses import asdict
from typing import Any
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

from .datasets import select_datasets
from .research import ResearchApiConfig, research_session


KNOWN_DATASET_SITES = {
    "ERA5": {
        "url": "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels",
        "access_type": "requires CDS account/API",
        "value": "global reanalysis background field",
    },
    "GFS": {
        "url": "https://www.ncei.noaa.gov/products/weather-climate-models/global-forecast",
        "access_type": "public NOAA/NCEP products",
        "value": "operational forecast background field",
    },
    "CMIP6": {
        "url": "https://esgf-node.llnl.gov/search/cmip6/",
        "access_type": "ESGF portal, large files",
        "value": "multi-model climate projection",
    },
    "CHIRPS": {
        "url": "https://www.chc.ucsb.edu/data/chirps",
        "access_type": "public download",
        "value": "high-resolution precipitation analysis",
    },
    "GPM": {
        "url": "https://gpm.nasa.gov/data",
        "access_type": "NASA data portal",
        "value": "satellite precipitation",
    },
    "IMERG": {
        "url": "https://gpm.nasa.gov/data/imerg",
        "access_type": "NASA data portal",
        "value": "merged satellite precipitation",
    },
    "TRMM": {
        "url": "https://gpm.nasa.gov/missions/trmm",
        "access_type": "NASA archive",
        "value": "legacy satellite precipitation",
    },
    "NOAA": {
        "url": "https://www.ncei.noaa.gov/",
        "access_type": "public portal/API, product dependent",
        "value": "station, reanalysis, forecast and climate products",
    },
    "NCEP": {
        "url": "https://www.ncei.noaa.gov/products/weather-climate-models",
        "access_type": "public portal/product dependent",
        "value": "forecast and reanalysis products",
    },
    "MERRA-2": {
        "url": "https://gmao.gsfc.nasa.gov/reanalysis/MERRA-2/",
        "access_type": "NASA Earthdata",
        "value": "NASA reanalysis",
    },
    "MERRA": {
        "url": "https://gmao.gsfc.nasa.gov/reanalysis/MERRA/",
        "access_type": "NASA Earthdata/archive",
        "value": "NASA reanalysis archive",
    },
    "station observations": {
        "url": "https://www.ncei.noaa.gov/products/land-based-station",
        "access_type": "station portal/API, country dependent",
        "value": "station observations for validation/interpolation",
    },
    "CMA": {
        "url": "https://data.cma.cn/",
        "access_type": "authorized platform",
        "value": "China meteorological observations and products",
    },
}


def normalize_dataset_name(name: str) -> str:
    lowered = name.lower()
    for known in KNOWN_DATASET_SITES:
        if known.lower() in lowered or lowered in known.lower():
            return known
    return name.strip()


def evaluate_dataset_hints(research_result: dict) -> list[dict]:
    hints = research_result.get("cross_paper_patterns", {}).get("dataset_hints_for_search", [])
    counts = dict(research_result.get("dataset_mentions", []))
    grouped: dict[str, dict[str, Any]] = {}
    for hint in hints:
        dataset = normalize_dataset_name(hint.get("dataset", ""))
        if not dataset:
            continue
        item = grouped.setdefault(
            dataset,
            {
                "dataset": dataset,
                "value_score": 0,
                "evidence": [],
                "methods": set(),
                "outputs": set(),
            },
        )
        item["value_score"] += 2 + int(10 * float(hint.get("relevance_score") or 0))
        item["evidence"].append({"paper_title": hint.get("paper_title", ""), "paper_url": hint.get("paper_url", "")})
        item["methods"].update(hint.get("methods") or [])
        item["outputs"].update(hint.get("outputs") or [])

    for dataset, count in counts.items():
        item = grouped.setdefault(dataset, {"dataset": dataset, "value_score": 0, "evidence": [], "methods": set(), "outputs": set()})
        item["value_score"] += 3 * int(count)

    results = []
    for item in grouped.values():
        dataset = item["dataset"]
        known = KNOWN_DATASET_SITES.get(dataset)
        results.append(
            {
                "dataset": dataset,
                "value_score": item["value_score"],
                "is_valuable": item["value_score"] >= 3,
                "evidence": item["evidence"][:5],
                "methods": sorted(item["methods"]),
                "outputs": sorted(item["outputs"]),
                "known_site": known or {},
                "judgement": "有价值，进入数据源搜索" if item["value_score"] >= 3 else "证据较弱，仅保留观察",
            }
        )
    results.sort(key=lambda x: x["value_score"], reverse=True)
    return results


def search_dataset_web(dataset: str, query: str, config: ResearchApiConfig, max_results: int = 3) -> tuple[list[dict], str | None]:
    session = research_session(config)
    search_query = f"{dataset} meteorological dataset download API {query}"
    url = f"https://duckduckgo.com/html/?q={quote_plus(search_query)}"
    try:
        response = session.get(url, timeout=5)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        results = []
        for anchor in soup.select("a.result__a")[:max_results]:
            href = anchor.get("href", "")
            title = anchor.get_text(" ", strip=True)
            snippet_node = anchor.find_parent("div", class_="result")
            snippet = snippet_node.get_text(" ", strip=True) if snippet_node else ""
            results.append({"title": title, "url": urljoin(url, href), "snippet": snippet[:300]})
        return results, None
    except Exception as exc:
        return [], str(exc)


def run_dataset_search_agent(query: str, research_result: dict, config: ResearchApiConfig | None = None) -> dict:
    config = config or ResearchApiConfig.from_env()
    local_recommendations = [asdict(item) for item in select_datasets(query)]
    valuable_hints = evaluate_dataset_hints(research_result)

    web_results = []
    errors = {}
    for hint in valuable_hints[:3]:
        dataset = hint["dataset"]
        known = hint.get("known_site") or {}
        if known:
            web_results.append(
                {
                    "dataset": dataset,
                    "source": "known_dataset_site",
                    "title": dataset,
                    "url": known.get("url", ""),
                    "access_type": known.get("access_type", ""),
                    "snippet": known.get("value", ""),
                    "value_score": hint["value_score"],
                }
            )
        search_results, error = search_dataset_web(dataset, query, config)
        if error:
            errors[dataset] = error
        for result in search_results:
            result.update({"dataset": dataset, "source": "web_search", "value_score": hint["value_score"]})
            web_results.append(result)

    non_downloadable = [
        {
            "dataset": hint["dataset"],
            "reason": hint.get("known_site", {}).get("access_type", "may require account/manual portal search"),
            "url": hint.get("known_site", {}).get("url", ""),
            "why_keep": "论文/共性信息显示有价值，即使不能自动下载也应作为人工查找来源。",
        }
        for hint in valuable_hints
        if hint.get("known_site", {}).get("access_type", "").lower().find("requires") >= 0
        or hint.get("known_site", {}).get("access_type", "").lower().find("authorized") >= 0
        or hint.get("known_site", {}).get("access_type", "").lower().find("portal") >= 0
    ]

    return {
        "local_recommendations": local_recommendations,
        "research_derived_dataset_hints": valuable_hints,
        "web_dataset_results": web_results,
        "non_downloadable_but_valuable": non_downloadable,
        "errors": errors,
    }
