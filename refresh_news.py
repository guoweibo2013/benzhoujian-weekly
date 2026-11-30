#!/usr/bin/env python3
"""Refresh the page's commentary and weekly-news data from public sources."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent
ISSUES_DIR = BASE_DIR / "issues"
DEFAULT_NEWS_SCRIPT = (
    Path.home() / ".codex" / "skills" / "cn-news-pulse" / "scripts" / "news_pulse.py"
)
PINS_PATH = BASE_DIR / "data" / "pins.json"
JSON_PATH = BASE_DIR / "data" / "latest.json"
JS_PATH = BASE_DIR / "assets" / "live-data.js"
TZ = ZoneInfo("Asia/Shanghai")

GROUP_RULES = [
    ("航天", r"神舟|长征|航天|卫星|火箭|一箭|飞船"),
    ("经济", r"PMI|制造业|消费|就业|统计|金融|投资|市场"),
    ("生态", r"河长|生态|环境|绿色|河湖|水利|垃圾|大气"),
    ("科技", r"人工智能|AI|数智|科技|物联网|机器人|芯片"),
    ("文化", r"非遗|文化|教育|校园|学校|阅读|展览|开幕"),
    ("法治", r"法治|公安|网络|数据|个人信息|规则|标准"),
]

BLOCKED_TERMS = re.compile(
    r"身亡|死亡|失联|事故|灾害|战争|冲突|涉嫌|获刑|双开|被查|性侵|暴力|"
    r"通报|查处|处罚|脏乱|违规|举报|投诉|男童|女子|男子"
)

COMMENTARY_ANGLES = {
    "tech_edu": ["技术与教育", "管理与信任", "指标与成长", "权责与边界"],
    "economy": ["增长与质量", "效率与公平", "市场与规则", "短期与长期"],
    "culture": ["传承与创新", "个体与公共", "形式与内涵", "守正与开放"],
    "default": ["事实与观点", "问题与原因", "规则与责任", "价值与选择"],
}

CATEGORY_COMMENTS = {
    "航天": "重大航天任务的稳定推进，既体现技术积累，也离不开长期投入与多系统协作。",
    "数智": "技术落地的价值不只在展示新工具，更在于能否进入真实场景并解决具体问题。",
    "标准": "参与国际标准制定，是产业能力转化为规则影响力的表现，背后离不开持续技术投入。",
    "文化": "传统文化进入校园，关键不只是活动形式，更在于能否形成持续理解与主动传承。",
    "经济": "单个数据只能呈现趋势的一部分，观察经济仍需结合结构变化与民生感受。",
    "生态": "生态治理从集中整治走向常态管理，说明公共议题既需要行动，也需要长期机制。",
    "法治": "规则越清晰，公众越能理解权利与责任的边界，公共信任也越容易建立。",
    "科技": "技术进展值得关注，但真正的进步还要看成果能否稳定应用并回应公共需求。",
    "要闻": "这条新闻既呈现事实进展，也为讨论公共责任与长期影响提供了材料。",
}


def run_pulse(news_script: Path, output: Path, hours: int, category: str = "all") -> dict:
    command = [
        sys.executable,
        str(news_script),
        "--hours",
        str(hours),
        "--limit",
        "100",
        "--emit",
        "json",
        "--output",
        str(output),
        "--timeout",
        "20",
        "--no-hot",
    ]
    if category != "all":
        command.extend(["--category", category])
    subprocess.run(command, check=True)
    return json.loads(output.read_text(encoding="utf-8"))


def clean_text(value: str) -> str:
    text = html.unescape(value or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^(?:时评|评论|观点)\s*[｜|]\s*", "", text)
    text = re.sub(
        r"^(?:IT之家\s*\d{1,2}\s*月\s*\d{1,2}\s*日消息[，,]\s*)",
        "",
        text,
    )
    text = re.sub(
        r"^(?:(?:中新网|中新社|新华社)[^。]{0,60}?电(?:\s*[（(][^）)]{0,80}[）)])?[，,]?\s*)",
        "",
        text,
    )
    return text.strip()


def short_summary(value: str, limit: int = 170) -> str:
    text = clean_text(value)
    sentences = re.split(r"(?<=[。！？])", text)
    result = ""
    for sentence in sentences:
        if result and len(result) + len(sentence) > limit:
            break
        result += sentence
    if not result:
        result = text[:limit]
    return result.strip()


def best_source(event: dict) -> dict:
    sources = event.get("sources") or []
    official = set(event.get("official_publishers") or [])
    for source in sources:
        if source.get("publisher") in official and source.get("url"):
            return source
    for source in sources:
        if source.get("url"):
            return source
    for item in event.get("timeline") or []:
        if item.get("url"):
            return {
                "publisher": item.get("publisher") or item.get("source") or "公开来源",
                "title": item.get("title") or event.get("title", ""),
                "url": item.get("url"),
                "published_at": item.get("time") or event.get("last_updated", ""),
            }
    return {}


def to_brief(event: dict, category: str) -> dict:
    source = best_source(event)
    return {
        "category": category,
        "title": source.get("title") or event.get("title", ""),
        "summary": short_summary(event.get("summary", "")),
        "comment": CATEGORY_COMMENTS.get(category, CATEGORY_COMMENTS["要闻"]),
        "source": source.get("publisher") or "公开来源",
        "url": source.get("url") or "",
        "published_at": source.get("published_at") or event.get("last_updated", ""),
    }


def title_key(value: str) -> str:
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", value or "")


def is_used(title: str, urls: set[str], used_items: list[dict]) -> bool:
    key = title_key(title)
    for used in used_items:
        if any(url and url in urls for url in used.get("urls", [])):
            return True
        used_key = used.get("key", "")
        if key and used_key and SequenceMatcher(None, key, used_key).ratio() >= 0.86:
            return True
    return False


def load_used_content(current_issue_id: str) -> tuple[list[dict], list[dict]]:
    used_briefs: list[dict] = []
    used_commentary: list[dict] = []
    if not ISSUES_DIR.exists():
        return used_briefs, used_commentary

    for data_path in sorted(ISSUES_DIR.glob("*/data/latest.json")):
        if data_path.parent.parent.name == current_issue_id:
            continue
        try:
            issue = json.loads(data_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        for brief in issue.get("briefs", []):
            used_briefs.append(
                {
                    "key": title_key(brief.get("title", "")),
                    "urls": [brief.get("url", "")],
                }
            )
        commentary = issue.get("commentary") or {}
        if commentary:
            used_commentary.append(
                {
                    "key": title_key(commentary.get("title", "")),
                    "urls": [commentary.get("source_url", "")],
                }
            )
    return used_briefs, used_commentary


def load_active_pins() -> list[dict]:
    if not PINS_PATH.exists():
        return []
    now = datetime.now(TZ)
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    active = []
    for pin in pins:
        expires = datetime.fromisoformat(pin.get("expires_at", "1970-01-01T00:00:00+08:00"))
        if expires > now:
            active.append({key: value for key, value in pin.items() if key != "expires_at"})
    return active


def select_briefs(
    events: list[dict], pins: list[dict], used_items: list[dict]
) -> list[dict]:
    selected = [
        pin
        for pin in pins
        if not is_used(pin.get("title", ""), {pin.get("url", "")}, used_items)
    ]
    used = {title_key(item["title"]) for item in selected}

    candidates = [
        event
        for event in events
        if not BLOCKED_TERMS.search(event.get("title", ""))
    ]

    for category, pattern in GROUP_RULES:
        if len(selected) >= 6:
            break
        matcher = re.compile(pattern, re.IGNORECASE)
        for event in candidates:
            key = title_key(event.get("title", ""))
            if not key or key in used or not matcher.search(event.get("title", "")):
                continue
            source = best_source(event)
            if is_used(
                source.get("title") or event.get("title", ""),
                {source.get("url", "")},
                used_items,
            ):
                continue
            selected.append(to_brief(event, category))
            used.add(key)
            break

    for event in candidates:
        if len(selected) >= 6:
            break
        key = title_key(event.get("title", ""))
        if not key or key in used:
            continue
        source = best_source(event)
        if is_used(
            source.get("title") or event.get("title", ""),
            {source.get("url", "")},
            used_items,
        ):
            continue
        selected.append(to_brief(event, "要闻"))
        used.add(key)

    return selected[:6]


def select_commentary(events: list[dict], used_items: list[dict]) -> dict:
    candidates = []
    for event in events:
        source = best_source(event)
        if not is_used(
            source.get("title") or event.get("title", ""),
            {source.get("url", "")},
            used_items,
        ):
            candidates.append(event)
    if not candidates:
        return {}

    preferred = re.compile(r"教育|课堂|学生|校园|技术|人工智能|AI|阅读|文化|青年", re.IGNORECASE)
    event = next(
        (
            candidate
            for candidate in candidates
            if preferred.search(
                f"{candidate.get('title', '')}{candidate.get('summary', '')}"
            )
        ),
        candidates[0],
    )
    source = best_source(event)
    title = source.get("title") or event.get("title", "")
    summary = short_summary(event.get("summary", ""), 150)
    text = f"{title}{summary}"

    if re.search(r"教育|课堂|学生|校园|人工智能|AI|技术", text, re.IGNORECASE):
        scope = "tech_edu"
        topic = "最新时评 · 技术与教育"
    elif re.search(r"经济|产业|市场|消费|就业", text):
        scope = "economy"
        topic = "最新时评 · 经济与民生"
    elif re.search(r"文化|非遗|传统|阅读", text):
        scope = "culture"
        topic = "最新时评 · 文化与传承"
    else:
        scope = "default"
        topic = "最新时评"

    return {
        "topic": topic,
        "title": title,
        "summary": summary,
        "source_name": source.get("publisher") or event.get("publishers", ["公开来源"])[0],
        "source_url": source.get("url") or "",
        "published_at": source.get("published_at") or event.get("last_updated", ""),
        "angles": COMMENTARY_ANGLES[scope],
    }


def build_prompts(commentary: dict, briefs: list[dict]) -> list[dict]:
    featured = max(briefs, key=lambda item: item.get("published_at", ""))
    return [
        {
            "type": "材料作文",
            "layout": "material",
            "heading": "阅读下面的材料，根据要求写作。",
            "materials": [
                f"本期时评《{commentary['title']}》提到：{commentary['summary']}",
                "面对新的技术、制度与公共讨论，我们既要看到便利和进步，也要追问规则、责任与人的成长。",
            ],
            "task": "以上材料引发了你怎样的联想和思考？请写一篇文章。",
            "rule": "要求：选准角度，确定立意，明确文体，自拟标题；不要套作，不得抄袭；不得泄露个人信息；不少于 800 字。",
            "angles": commentary.get("angles", []),
        },
        {
            "type": "新闻时评",
            "layout": "task",
            "heading": "阅读下面的新闻材料，根据要求写作。",
            "materials": [
                f"{featured['title']}。{featured['summary']}",
            ],
            "task": "请结合这则新闻，自选角度，写一篇不超过 800 字的时评，表达你对事件意义、公共责任或长期影响的理解。",
            "rule": "要求：观点明确，事实与判断分开，论证合理；不要套作，不得抄袭；不得泄露个人信息。",
            "angles": [featured["category"], "公共责任", "长期影响"],
        },
    ]


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        handle.write(content)
        temp_name = handle.name
    os.replace(temp_name, path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--news-script",
        type=Path,
        default=DEFAULT_NEWS_SCRIPT,
        help="Path to the existing cn-news-pulse news_pulse.py script.",
    )
    parser.add_argument("--hours", type=int, default=72)
    args = parser.parse_args()

    if not args.news_script.exists():
        raise SystemExit(f"News source script not found: {args.news_script}")

    previous = {}
    current_issue_id = datetime.now(TZ).date().isoformat()
    current_issue_exists = (ISSUES_DIR / current_issue_id / "data" / "latest.json").exists()
    if JSON_PATH.exists():
        try:
            previous = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            previous = {}

    with tempfile.TemporaryDirectory(prefix="benzhoujian-news-") as temp_dir:
        temp = Path(temp_dir)
        news = run_pulse(args.news_script, temp / "news.json", args.hours)
        commentary = run_pulse(
            args.news_script, temp / "commentary.json", args.hours, "commentary"
        )

    used_briefs, used_commentary = load_used_content(current_issue_id)
    briefs = select_briefs(
        news.get("events", []),
        load_active_pins(),
        used_briefs,
    )
    commentary_item = select_commentary(commentary.get("events", []), used_commentary)

    if not briefs and current_issue_exists and previous.get("briefs"):
        briefs = previous["briefs"]
    if not commentary_item and current_issue_exists and previous.get("commentary"):
        commentary_item = previous["commentary"]
    if not briefs or not commentary_item:
        raise SystemExit("Refresh produced no usable news; existing files were kept.")

    payload = {
        "generated_at": datetime.now(TZ).replace(microsecond=0).isoformat(),
        "commentary": commentary_item,
        "briefs": briefs,
        "prompts": build_prompts(commentary_item, briefs),
    }
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    atomic_write(JSON_PATH, serialized + "\n")
    atomic_write(
        JS_PATH,
        f"window.__BENZHOUJIAN_LIVE__ = {serialized};\n",
    )
    print(f"Updated {JSON_PATH}")
    print(f"Updated {JS_PATH}")
    print(f"Briefs: {len(briefs)} | Commentary: {commentary_item['title']}")


if __name__ == "__main__":
    main()
