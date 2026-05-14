from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup


DEFAULT_START_URLS = ["https://bbs.06climate.com/"]
USER_AGENT = "MeteoAgentCourseProject/0.1 (+educational research; public pages only)"


@dataclass
class ForumPost:
    title: str
    url: str
    section: str = ""
    text: str = ""
    source: str = "qxhome"


@dataclass
class ForumQA:
    query: str
    answer: str
    answer_steps: list[str]
    source_url: str
    title: str
    question_text: str
    answers: list[dict[str, str]]
    section: str = ""
    source: str = "qxhome"


def write_jsonl(records: Iterable[ForumPost], path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")
            count += 1
    return count


def read_jsonl(path: Path) -> list[ForumPost]:
    records: list[ForumPost] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            item = json.loads(line)
            records.append(ForumPost(**{k: item.get(k, "") for k in ForumPost.__dataclass_fields__}))
    return records


def write_qa_jsonl(records: Iterable[ForumQA], path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")
            count += 1
    return count


def _clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text.replace("\u3000", " ")


def _clean_message_text(text: str) -> str:
    text = _clean_text(text)
    noise_patterns = [
        r"本帖最后由\s+.*?\s+于\s+[\d\-:\s]+\s+编辑",
        r"登录后查看更多精彩内容~\s*您需要\s*登录\s*才可以下载或查看，没有帐号？\s*立即注册\s*x?",
        r"登录/注册后可看大图",
        r"下载附件\s*保存到相册\s*[\d\-:\s]+\s*上传",
        r"本帖为密码帖\s*,?\s*请输入密码\s*提交?",
        r"密码修改失败请联系微信：?\s*\w+",
        r"分享到：.*?(收藏|回复|举报|支持|反对)",
        r"(回复|支持|反对|使用道具|举报|显身卡|提升卡|置顶卡|沉默卡|喧嚣卡|变色卡|抢沙发|千斤顶)\s*$",
    ]
    for pattern in noise_patterns:
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(QQ空间|新浪微博|腾讯微博|人人网|更多|收藏|分享|淘帖|赞|踩)\b", " ", text)
    return _clean_text(text)


def _is_stepwise_answer(text: str) -> bool:
    if not text:
        return False
    patterns = [
        r"(^|[。；;]\s*)(首先|先|然后|其次|最后|第一|第二|第三)",
        r"(^|\s)(1[\.、)]|2[\.、)]|3[\.、)])",
        r"(步骤|流程|代码|命令|参数|检查|下载|处理|运行)",
    ]
    return sum(1 for pattern in patterns if re.search(pattern, text)) >= 1


def _answer_quality_score(text: str) -> int:
    score = min(len(text) // 80, 8)
    for keyword in ["代码", "步骤", "下载", "参数", "数据", "运行", "处理", "检查", "解决", "参考"]:
        if keyword in text:
            score += 2
    if _is_stepwise_answer(text):
        score += 4
    return score


def _has_domain_marker(text: str) -> bool:
    domain_markers = [
        "数据",
        "资料",
        "下载",
        "降水",
        "气温",
        "风场",
        "雷达",
        "卫星",
        "站点",
        "格点",
        "栅格",
        "模式",
        "WRF",
        "ERA5",
        "GFS",
        "CMIP",
        "Python",
        "NCL",
        "GrADS",
        "MATLAB",
        "Cartopy",
        "NetCDF",
        "GRIB",
        "shp",
        "绘图",
        "画图",
        "报错",
        "同化",
        "插值",
        "预报",
        "降尺度",
        "统计",
        "极值",
        "Gamma",
    ]
    return any(marker.lower() in text.lower() for marker in domain_markers)


def _has_question_marker(text: str) -> bool:
    question_markers = [
        "？",
        "?",
        "怎么",
        "如何",
        "为什么",
        "报错",
        "求助",
        "请问",
        "问题",
        "不能",
        "失败",
        "怎样",
        "哪里",
        "是否",
        "能否",
        "求教",
        "请教",
    ]
    explicit_request = bool(re.search(r"(求|求助|求教|请教).{0,20}(数据|资料|脚本|代码|程序|下载)", text))
    return explicit_request or any(marker in text for marker in question_markers)


def _is_solution_like(title: str, text: str) -> bool:
    blob = f"{title} {text}"
    solution_markers = [
        "解决方法",
        "问题详解",
        "方法介绍",
        "教程",
        "讲解",
        "脚本",
        "程序",
        "命令",
        "用法",
        "下载",
        "数据的网站",
        "学习贴",
        "经验",
        "分享",
    ]
    return _has_domain_marker(blob) and any(marker in blob for marker in solution_markers)


def _is_qa_like(title: str, question_text: str) -> bool:
    blob = f"{title} {question_text}"
    bad_markers = [
        "VIP攻略",
        "公告",
        "版规",
        "目录",
        "合集",
        "招聘",
        "灌水",
        "签到",
        "笔试",
        "面试",
        "公司怎么样",
        "密码帖",
        "请输入密码",
        "本帖为密码帖",
        "出售",
        "情怀",
        "提问的智慧",
    ]
    if any(marker in blob for marker in bad_markers):
        return False
    return _has_domain_marker(blob) and (_has_question_marker(blob) or _is_solution_like(title, question_text))


def _discuz_post_blocks(soup: BeautifulSoup) -> list:
    selectors = [
        "td[id^=postmessage_]",
        "td.t_f",
        "div[id^=post_]",
        "table[id^=pid]",
        ".plhin",
        ".pcb",
    ]
    for selector in selectors:
        blocks = soup.select(selector)
        if blocks:
            return blocks
    return soup.find_all(["article", "div"], limit=20)


def parse_thread_qa_html(html: str, url: str, source: str = "qxhome") -> ForumQA | None:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "form"]):
        tag.decompose()

    title = ""
    for selector in ["#thread_subject", "h1", "title"]:
        node = soup.select_one(selector)
        if node:
            title = _clean_text(node.get_text(" "))
            break
    if not title:
        return None

    blocks = _discuz_post_blocks(soup)
    texts: list[str] = []
    for block in blocks:
        text = _clean_message_text(block.get_text(" "))
        text = re.sub(r"(发表于|回复|楼主|只看该作者|电梯直达|返回列表).{0,80}", " ", text)
        text = _clean_message_text(text)
        if len(text) >= 8 and text not in texts:
            texts.append(text)

    if not texts:
        body = _clean_text(soup.get_text(" "))
        texts = [body[:1200]] if body else []

    question_text = texts[0] if texts else ""
    solution_like = _is_solution_like(title, question_text) and not _has_question_marker(question_text[:180])
    reply_texts = texts[1:] if len(texts) > 1 else []
    answers = [
        {
            "rank": str(index + 1),
            "text": reply,
            "quality_score": str(_answer_quality_score(reply)),
            "is_stepwise": str(_is_stepwise_answer(reply)).lower(),
        }
        for index, reply in enumerate(reply_texts)
    ]
    answers.sort(key=lambda item: int(item["quality_score"]), reverse=True)

    useful_answers = [item["text"] for item in answers if int(item["quality_score"]) >= 3]
    if not useful_answers:
        useful_answers = [item["text"] for item in answers[:3]]
    if solution_like and question_text:
        useful_answers = [question_text] + useful_answers
    answer = "\n\n".join(useful_answers[:5])
    answer_steps = [item["text"] for item in answers if item["is_stepwise"] == "true"][:5]
    if solution_like and _is_stepwise_answer(question_text):
        answer_steps = [question_text] + answer_steps
    query = title if not question_text else f"{title}\n{question_text[:800]}"
    if solution_like:
        query = f"如何解决或复现：{title}？\n{question_text[:360]}"

    return ForumQA(
        query=query,
        answer=answer,
        answer_steps=answer_steps,
        source_url=url,
        title=title,
        question_text=question_text,
        answers=answers[:12],
        source=source,
    )


def _looks_like_discuz_thread(href: str) -> bool:
    if not href:
        return False
    bad_parts = ["member.php", "logging.php", "post.php", "misc.php", "search.php"]
    if any(part in href for part in bad_parts):
        return False
    return any(part in href for part in ["thread-", "viewthread", "tid=", "forum.php?mod=viewthread"])


def parse_forum_html(html: str, base_url: str, source: str = "qxhome") -> list[ForumPost]:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    records: list[ForumPost] = []
    seen: set[str] = set()

    current_section = ""
    for element in soup.find_all(["h2", "h3", "th", "td", "a"]):
        if element.name in {"h2", "h3", "th", "td"}:
            text = _clean_text(element.get_text(" "))
            if 2 <= len(text) <= 30 and any(k in text for k in ["提问", "Python", "GrADS", "数据", "模式", "统计", "观测"]):
                current_section = text
            continue

        href = element.get("href", "")
        title = _clean_text(element.get_text(" "))
        if len(title) < 4 or not _looks_like_discuz_thread(href):
            continue

        url = urljoin(base_url, href)
        if url in seen:
            continue
        seen.add(url)
        parent_text = _clean_text(element.parent.get_text(" ")) if element.parent else ""
        records.append(
            ForumPost(
                title=title[:200],
                url=url,
                section=current_section[:80],
                text=parent_text[:500],
                source=source,
            )
        )

    return records


class PublicForumCrawler:
    """Small, conservative crawler for public forum pages."""

    def __init__(
        self,
        delay_seconds: float = 2.0,
        timeout: int = 15,
        user_agent: str = USER_AGENT,
        trust_env_proxy: bool = False,
        verify_ssl: bool = True,
    ):
        self.delay_seconds = delay_seconds
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.session = requests.Session()
        self.session.trust_env = trust_env_proxy
        self.session.headers.update({"User-Agent": user_agent})
        self._robots: dict[str, RobotFileParser | None] = {}

    def _robot_parser(self, url: str) -> RobotFileParser | None:
        parsed = urlparse(url)
        root = f"{parsed.scheme}://{parsed.netloc}"
        if root in self._robots:
            return self._robots[root]

        parser = RobotFileParser()
        parser.set_url(urljoin(root, "/robots.txt"))
        try:
            parser.read()
        except Exception:
            self._robots[root] = None
            return None
        self._robots[root] = parser
        return parser

    def allowed(self, url: str) -> bool:
        parser = self._robot_parser(url)
        if parser is None:
            return True
        return parser.can_fetch(USER_AGENT, url)

    def fetch(self, url: str) -> str:
        if not self.allowed(url):
            raise PermissionError(f"Blocked by robots.txt: {url}")
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self.session.get(url, timeout=self.timeout, verify=self.verify_ssl)
                response.raise_for_status()
                if not response.encoding or response.encoding.lower() == "iso-8859-1":
                    response.encoding = response.apparent_encoding
                time.sleep(self.delay_seconds)
                return response.text
            except requests.RequestException as exc:
                last_error = exc
                time.sleep(self.delay_seconds * (attempt + 1))
        raise RuntimeError(f"Failed to fetch {url}: {last_error}")

    def crawl(self, start_urls: list[str], max_pages: int = 5) -> list[ForumPost]:
        queue = list(dict.fromkeys(start_urls))
        visited: set[str] = set()
        records: list[ForumPost] = []
        allowed_hosts = {urlparse(u).netloc for u in start_urls}

        while queue and len(visited) < max_pages:
            url = queue.pop(0)
            if url in visited:
                continue
            visited.add(url)
            try:
                html = self.fetch(url)
            except Exception:
                continue
            records.extend(parse_forum_html(html, url))

            soup = BeautifulSoup(html, "html.parser")
            for link in soup.find_all("a", href=True):
                child = urljoin(url, link["href"])
                parsed = urlparse(child)
                if parsed.scheme not in {"http", "https"} or parsed.netloc not in allowed_hosts:
                    continue
                if child not in visited and any(key in child for key in ["forum", "fid", "thread"]):
                    queue.append(child)
        return records

    def crawl_qa_benchmark(self, start_urls: list[str], max_pages: int = 5, max_threads: int = 30) -> list[ForumQA]:
        posts = self.crawl(start_urls, max_pages=max_pages)
        qa_records: list[ForumQA] = []
        seen: set[str] = set()
        for post in posts:
            if post.url in seen or len(qa_records) >= max_threads:
                continue
            seen.add(post.url)
            try:
                html = self.fetch(post.url)
                qa = parse_thread_qa_html(html, post.url)
            except Exception:
                qa = None
            if qa and (qa.answer or qa.answer_steps) and _is_qa_like(qa.title, qa.question_text):
                qa.section = post.section
                qa_records.append(qa)
        return qa_records


TAXONOMY: dict[str, list[str]] = {
    "数据获取/下载": ["数据", "下载", "NCDC", "天擎", "CMADaaS", "ERA5", "GFS", "CMIP", "NOAA", "站点", "接口"],
    "编程作图": ["Python", "Cartopy", "Matplotlib", "GrADS", "NCL", "MATLAB", "画图", "投影", "色标", "shp"],
    "数值模式/模式诊断": ["WRF", "CMAQ", "模式", "预报", "背景场", "排放", "驱动", "报错", "namelist"],
    "同化/站点转栅格": ["同化", "订正", "nudging", "EnKF", "3DVAR", "4DVAR", "插值", "站点", "栅格", "IDW", "Kriging"],
    "气候统计/极值": ["极值", "高温", "降水", "趋势", "SPI", "SPEI", "气候统计", "多年", "逐月"],
    "分布处理/偏态长尾": ["Gamma", "正态", "偏态", "长尾", "拟合", "分布", "标准化", "Box-Cox", "log"],
    "多模式选择/集合": ["多模式", "模式选择", "集合", "CMIP6", "历史", "情景", "SSP", "降尺度"],
}


def categorize_post(post: ForumPost) -> dict[str, int]:
    blob = f"{post.title} {post.section} {post.text}".lower()
    scores: dict[str, int] = {}
    for category, keywords in TAXONOMY.items():
        score = 0
        for keyword in keywords:
            score += blob.count(keyword.lower())
        if score:
            scores[category] = score
    if not scores:
        scores["其他/待人工标注"] = 1
    return scores


def analyze_posts(posts: list[ForumPost]) -> dict:
    category_counts: Counter[str] = Counter()
    primary_category_counts: Counter[str] = Counter()
    category_examples: dict[str, list[dict[str, str]]] = defaultdict(list)
    keyword_counts: Counter[str] = Counter()

    for post in posts:
        scores = categorize_post(post)
        main_category = max(scores, key=scores.get)
        primary_category_counts[main_category] += 1
        for category in scores:
            category_counts[category] += 1
            if len(category_examples[category]) < 5:
                category_examples[category].append({"title": post.title, "url": post.url, "section": post.section})

        blob = f"{post.title} {post.text}"
        for category, keywords in TAXONOMY.items():
            for keyword in keywords:
                if keyword.lower() in blob.lower():
                    keyword_counts[keyword] += 1

    total = max(len(posts), 1)
    ranked_categories = [
        {
            "category": category,
            "count": count,
            "share": round(count / total, 3),
            "examples": category_examples[category],
        }
        for category, count in category_counts.most_common()
    ]
    primary_categories = [
        {"category": category, "count": count, "share": round(count / total, 3)}
        for category, count in primary_category_counts.most_common()
    ]

    research_needs = infer_research_needs(ranked_categories)
    return {
        "total_posts": len(posts),
        "note": "categories 是多标签统计；primary_categories 是每条帖子得分最高的主类。",
        "categories": ranked_categories,
        "primary_categories": primary_categories,
        "top_keywords": keyword_counts.most_common(30),
        "research_needs": research_needs,
    }


def infer_research_needs(ranked_categories: list[dict]) -> list[str]:
    present = {item["category"] for item in ranked_categories}
    needs: list[str] = []
    if "数据获取/下载" in present:
        needs.append("需要一个数据源选择与下载助手：根据任务自动推荐 ERA5/GFS/CMIP6/站点等数据，并生成可复现下载步骤。")
    if "编程作图" in present:
        needs.append("需要代码助手把 NetCDF/CSV/站点数据转成标准图表与诊断结果，减少投影、边界、色标等重复问题。")
    if "数值模式/模式诊断" in present:
        needs.append("需要模式结果诊断流程：变量检查、单位检查、背景场/驱动数据说明、与观测对比。")
    if "同化/站点转栅格" in present:
        needs.append("需要轻量同化/客观分析工具：先用 IDW/Kriging 把站点转栅格，再与模式背景场做 nudging 或偏差订正。")
    if "分布处理/偏态长尾" in present:
        needs.append("需要降水等非正态变量的分布处理：零值处理、Gamma/经验分布标准化、极值诊断。")
    if "多模式选择/集合" in present:
        needs.append("需要多模式数据选择策略：按变量、区域、时段、分辨率、历史表现筛选模式并记录依据。")
    return needs


def load_posts_from_html_dir(html_dir: Path) -> list[ForumPost]:
    posts: list[ForumPost] = []
    for html_file in sorted(html_dir.glob("*.html")):
        posts.extend(parse_forum_html(html_file.read_text(encoding="utf-8", errors="ignore"), html_file.as_uri(), source="html_export"))
    return posts


def main_crawl(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-url", action="append", dest="start_urls", default=None)
    parser.add_argument("--max-pages", type=int, default=5)
    parser.add_argument("--delay", type=float, default=2.0)
    parser.add_argument("--trust-env-proxy", action="store_true")
    parser.add_argument("--allow-insecure-ssl", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("data/qxhome_public_posts.jsonl"))
    args = parser.parse_args(argv)

    crawler = PublicForumCrawler(delay_seconds=args.delay, trust_env_proxy=args.trust_env_proxy, verify_ssl=not args.allow_insecure_ssl)
    records = crawler.crawl(args.start_urls or DEFAULT_START_URLS, max_pages=args.max_pages)
    count = write_jsonl(records, args.out)
    print(f"Wrote {count} public forum records to {args.out}")


def main_build_qa(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-url", action="append", dest="start_urls", default=None)
    parser.add_argument("--max-pages", type=int, default=5)
    parser.add_argument("--max-threads", type=int, default=30)
    parser.add_argument("--delay", type=float, default=2.0)
    parser.add_argument("--trust-env-proxy", action="store_true")
    parser.add_argument("--allow-insecure-ssl", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("data/qxhome_qa_benchmark.jsonl"))
    parser.add_argument("--html-dir", type=Path)
    args = parser.parse_args(argv)

    if args.html_dir:
        records: list[ForumQA] = []
        for html_file in sorted(args.html_dir.glob("*.html")):
            qa = parse_thread_qa_html(
                html_file.read_text(encoding="utf-8", errors="ignore"),
                html_file.as_uri(),
                source="html_export",
            )
            if qa:
                records.append(qa)
    else:
        crawler = PublicForumCrawler(delay_seconds=args.delay, trust_env_proxy=args.trust_env_proxy, verify_ssl=not args.allow_insecure_ssl)
        records = crawler.crawl_qa_benchmark(
            args.start_urls or DEFAULT_START_URLS,
            max_pages=args.max_pages,
            max_threads=args.max_threads,
        )

    count = write_qa_jsonl(records, args.out)
    print(f"Wrote {count} QA benchmark records to {args.out}")


def main_analyze(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/sample_forum_posts.jsonl"))
    parser.add_argument("--html-dir", type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs/forum_analysis.json"))
    args = parser.parse_args(argv)

    if args.html_dir:
        posts = load_posts_from_html_dir(args.html_dir)
    else:
        posts = read_jsonl(args.input)

    result = analyze_posts(posts)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
