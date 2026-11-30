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
    return issue_dir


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
