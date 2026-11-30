#!/usr/bin/env python3
"""Create an immutable page snapshot and the issue archive."""

from __future__ import annotations

import html
import json
import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent
ISSUES_DIR = BASE_DIR / "issues"
INDEX_PATH = ISSUES_DIR / "index.json"
INDEX_HTML_PATH = ISSUES_DIR / "index.html"
TZ = ZoneInfo("Asia/Shanghai")


def escape(value: str) -> str:
    return html.escape(value or "", quote=True)


def load_archive() -> list[dict]:
    if not INDEX_PATH.exists():
        return []
    try:
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def create_snapshot(issue_id: str, data: dict) -> Path:
    issue_dir = ISSUES_DIR / issue_id
    (issue_dir / "assets").mkdir(parents=True, exist_ok=True)
    (issue_dir / "data").mkdir(parents=True, exist_ok=True)

    for filename in ("styles.css", "app.js", "live-data.js", "favicon.svg"):
        shutil.copy2(BASE_DIR / "assets" / filename, issue_dir / "assets" / filename)
    shutil.copy2(BASE_DIR / "data" / "latest.json", issue_dir / "data" / "latest.json")

    page = (BASE_DIR / "index.html").read_text(encoding="utf-8")
    page = page.replace(
        'href="./issues/index.html"',
        'href="../../issues/index.html"',
    )
    page = page.replace(
        'href="./downloads/latest.pdf"',
        'href="./benzhoujian.pdf"',
    )
    page = page.replace(
        'href="./about.html"',
        'href="../../about.html"',
    )
    (issue_dir / "index.html").write_text(page, encoding="utf-8")
    (issue_dir / "print.html").write_text(build_print_page(data), encoding="utf-8")
    return issue_dir


def build_print_page(data: dict) -> str:
    commentary = data["commentary"]
    briefs = data["briefs"][:6]
    prompts = data.get("prompts", [])[:2]
    published = datetime.fromisoformat(data["generated_at"]).astimezone(TZ)

    brief_cards = []
    for brief in briefs:
        brief_cards.append(
            f"""
            <article class="brief-card">
              <div class="brief-category">{escape(brief['category'])}</div>
              <h3>{escape(brief['title'])}</h3>
              <p class="summary">{escape(brief['summary'])}</p>
              <p class="comment"><b>短评</b>{escape(brief.get('comment', ''))}</p>
              <div class="meta">{escape(brief['source'])} · {escape(brief['published_at'][5:16].replace('T', ' '))}</div>
            </article>
            """
        )

    prompt_cards = []
    for prompt in prompts:
        materials = "".join(
            f"<p>{escape(paragraph)}</p>" for paragraph in prompt.get("materials", [])
        )
        angles = "".join(
            f"<span>{escape(angle)}</span>" for angle in prompt.get("angles", [])[:4]
        )
        prompt_cards.append(
            f"""
            <article class="prompt-card">
              <div class="prompt-type">{escape(prompt['type'])}</div>
              <h3>{escape(prompt['heading'])}</h3>
              <div class="prompt-materials">{materials}</div>
              <p class="prompt-task">{escape(prompt['task'])}</p>
              <p class="prompt-rule">{escape(prompt['rule'])}</p>
              <div class="angles">{angles}</div>
            </article>
            """
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>本周见 · {published.strftime('%Y年%m月%d日')}</title>
  <style>
    @page {{ size: A4; margin: 0; }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: #fff; color: #1f2926; }}
    body {{
      font-family: "Songti SC", "Noto Serif CJK SC", "Source Han Serif SC", serif;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    .page {{
      width: 210mm;
      height: 297mm;
      padding: 8mm 12mm 7mm;
      overflow: hidden;
      page-break-after: always;
      background: #f5f0e6;
    }}
    .page:last-child {{ page-break-after: auto; }}
    .top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      height: 10mm;
      margin-bottom: 3mm;
      padding-bottom: 3mm;
      border-bottom: .4mm solid #cfc4b2;
    }}
    .brand {{ display: flex; align-items: center; gap: 2.5mm; }}
    .seal {{
      display: grid;
      width: 8mm;
      height: 8mm;
      place-items: center;
      color: #fff9ef;
      background: #b14830;
      font-size: 4.8mm;
      line-height: 1;
    }}
    .brand strong {{ font-size: 5.2mm; letter-spacing: .5mm; }}
    .date {{ color: #8d3c29; font-size: 3.2mm; }}
    .section-title {{
      display: flex;
      align-items: baseline;
      gap: 3mm;
      margin-bottom: 3.5mm;
    }}
    .section-title b {{
      color: #b14830;
      font: 700 3mm sans-serif;
    }}
    .section-title h2 {{
      margin: 0;
      font-size: 9mm;
      font-weight: 500;
      letter-spacing: -.4mm;
    }}
    .lead {{
      display: grid;
      grid-template-columns: 1fr 54mm;
      gap: 5mm;
      margin-bottom: 5mm;
      break-inside: avoid;
    }}
    .lead-main {{
      padding: 6mm;
      background: #fffaf1;
      border-left: 1mm solid #b14830;
    }}
    .kicker {{ margin: 0 0 2mm; color: #b14830; font-size: 2.8mm; }}
    .lead h1 {{
      margin: 0 0 3mm;
      font-size: 10.5mm;
      font-weight: 600;
      line-height: 1.32;
    }}
    .lead-summary {{ margin: 0; font-size: 3.5mm; line-height: 1.7; }}
    .angles {{
      display: flex;
      flex-wrap: wrap;
      gap: 1.5mm;
      margin-top: 3.5mm;
    }}
    .angles span {{
      padding: 1.3mm 2.3mm;
      border: .2mm solid #b7c9c1;
      border-radius: 10mm;
      color: #2d5a4f;
      font-size: 2.5mm;
    }}
    .reading-guide {{
      padding: 6mm;
      color: #fff8ed;
      background: #2d5a4f;
      font-size: 3.2mm;
      line-height: 1.72;
    }}
    .reading-guide b {{
      display: block;
      margin-bottom: 3mm;
      color: #bcd0c8;
      font-size: 2.7mm;
      letter-spacing: .5mm;
    }}
    .news-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 3mm;
    }}
    .brief-card {{
      height: 46mm;
      padding: 3mm;
      overflow: hidden;
      background: #fffaf1;
      border: .25mm solid #d5cab8;
    }}
    .brief-category {{
      display: inline-block;
      margin-bottom: 1.5mm;
      padding: .7mm 2mm;
      color: #2d5a4f;
      border: .2mm solid #b7c9c1;
      border-radius: 5mm;
      font: 2.4mm sans-serif;
    }}
    .brief-card h3 {{
      display: -webkit-box;
      margin: 0 0 1.4mm;
      overflow: hidden;
      font-size: 3.9mm;
      line-height: 1.35;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 2;
    }}
    .brief-card .summary,
    .brief-card .comment {{
      display: -webkit-box;
      margin: 0;
      overflow: hidden;
      font-size: 2.35mm;
      line-height: 1.45;
      -webkit-box-orient: vertical;
    }}
    .brief-card .summary {{ -webkit-line-clamp: 3; }}
    .brief-card .comment {{ margin-top: 1.2mm; -webkit-line-clamp: 2; }}
    .brief-card .comment b {{
      margin-right: 1.5mm;
      color: #b14830;
      font-weight: 500;
    }}
    .meta {{
      margin-top: 1mm;
      color: #767970;
      font: 2.1mm sans-serif;
    }}
    .page-footer {{
      margin-top: 3mm;
      color: #777a72;
      font: 2.2mm sans-serif;
      text-align: right;
    }}
    .prompt-stack {{ display: grid; gap: 8mm; }}
    .prompt-card {{
      padding: 9mm;
      background: #fffaf1;
      border: .25mm solid #beb3a1;
      break-inside: avoid;
    }}
    .prompt-type {{
      display: inline-block;
      padding: 1.2mm 2.5mm;
      color: #fffaf1;
      background: #2d5a4f;
      font: 2.7mm sans-serif;
    }}
    .prompt-card h3 {{
      margin: 4mm 0 3mm;
      font-size: 6mm;
      line-height: 1.4;
    }}
    .prompt-card h3 + .prompt-materials p:first-child {{ margin-top: 0; }}
    .prompt-materials {{
      padding-left: 4mm;
      border-left: .6mm solid #b14830;
    }}
    .prompt-materials p {{
      display: -webkit-box;
      margin: 0 0 2mm;
      overflow: hidden;
      font-size: 3.6mm;
      line-height: 1.7;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 6;
    }}
    .prompt-task {{
      margin: 3.5mm 0 0;
      font-size: 3.6mm;
      font-weight: 600;
      line-height: 1.6;
    }}
    .prompt-rule {{
      margin: 2mm 0 0;
      color: #6f736d;
      font: 2.9mm/1.6 sans-serif;
    }}
  </style>
</head>
<body>
  <section class="page">
    <header class="top">
      <div class="brand"><span class="seal">见</span><strong>本周见</strong></div>
      <div class="date">{published.strftime('%Y年%m月%d日')} · 两页版</div>
    </header>
    <div class="section-title"><b>01</b><h2>时评</h2></div>
    <section class="lead">
      <div class="lead-main">
        <p class="kicker">{escape(commentary.get('topic', '最新时评'))}</p>
        <h1>{escape(commentary['title'])}</h1>
        <p class="lead-summary">{escape(commentary['summary'])}</p>
        <div class="angles">
          {''.join(f'<span>{escape(angle)}</span>' for angle in commentary.get('angles', []))}
        </div>
      </div>
      <div class="reading-guide">
        <b>阅读抓手</b>
        先分清可核对的事实、作者的主张与建议，再判断建议是否回应了真实问题，又限制了谁的权利。
      </div>
    </section>
    <div class="section-title"><b>02</b><h2>一周要闻快讯</h2></div>
    <div class="news-grid">{''.join(brief_cards)}</div>
    <div class="page-footer">公开测试版 · 内容自动聚合，仅供作文学习参考 · 第 1 页</div>
  </section>

  <section class="page">
    <header class="top">
      <div class="brand"><span class="seal">见</span><strong>本周见</strong></div>
      <div class="date">{published.strftime('%Y年%m月%d日')} · 两页版</div>
    </header>
    <div class="section-title"><b>03</b><h2>作文题</h2></div>
    <div class="prompt-stack">{''.join(prompt_cards)}</div>
    <div class="page-footer">公开测试版 · 时评、新闻摘要与作文题见站内对应原文 · 第 2 页</div>
  </section>
</body>
</html>
"""


def build_archive_page(entries: list[dict]) -> str:
    cards = []
    for entry in entries:
        cards.append(
            f"""
            <article class="archive-card">
              <time datetime="{escape(entry['published_at'])}">{escape(entry['display_date'])}</time>
              <h2>{escape(entry['title'])}</h2>
              <p>{escape(entry['summary'])}</p>
              <div class="archive-actions">
                <a href="./{escape(entry['id'])}/index.html">阅读本期</a>
                <a href="./{escape(entry['id'])}/benzhoujian.pdf" download="本周见-{escape(entry['id'])}.pdf">下载 PDF</a>
              </div>
            </article>
            """
        )

    return f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="本周见历期作文素材周刊与 PDF 下载。" />
    <title>往期下载｜本周见</title>
    <link rel="icon" href="../assets/favicon.svg" type="image/svg+xml" />
    <link rel="stylesheet" href="../assets/styles.css" />
  </head>
  <body>
    <header class="masthead">
      <a class="brand" href="../index.html" aria-label="返回本周见首页">
        <span class="brand-seal" aria-hidden="true">见</span>
        <span class="brand-name">本周见</span>
      </a>
      <p class="publication">高中生作文素材周刊</p>
      <time>往期</time>
    </header>
    <main class="archive-page">
      <header class="archive-intro">
        <div>
          <p class="topic">每一期都可保存</p>
          <h1>往期下载</h1>
        </div>
        <a href="../index.html">返回本期 →</a>
      </header>
      <div class="archive-grid">
        {''.join(cards)}
      </div>
    </main>
    <footer class="public-footer">
      <span>公开测试版 · 时事内容自动聚合，仅供作文学习参考</span>
      <a href="../about.html">来源与使用说明</a>
    </footer>
  </body>
</html>
"""


def main() -> None:
    data = json.loads((BASE_DIR / "data" / "latest.json").read_text(encoding="utf-8"))
    published = datetime.fromisoformat(data["generated_at"])
    issue_id = published.astimezone(TZ).date().isoformat()
    issue_dir = create_snapshot(issue_id, data)

    entry = {
        "id": issue_id,
        "published_at": published.isoformat(),
        "display_date": published.astimezone(TZ).strftime("%Y年%m月%d日"),
        "title": data["commentary"]["title"],
        "summary": data["commentary"]["summary"],
        "pdf": f"{issue_id}/benzhoujian.pdf",
        "page": f"{issue_id}/index.html",
    }

    archive = [item for item in load_archive() if item.get("id") != issue_id]
    archive.append(entry)
    archive.sort(key=lambda item: item["published_at"], reverse=True)

    INDEX_PATH.write_text(
        json.dumps(archive, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    INDEX_HTML_PATH.write_text(build_archive_page(archive), encoding="utf-8")
    print(f"Prepared issue {issue_id} at {issue_dir}")


if __name__ == "__main__":
    main()
