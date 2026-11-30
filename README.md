# 本周见 · GitHub Pages 公开测试版

页面包含三个板块：

1. 时评
2. 一周要闻快讯
3. 作文题

首页右上角的“下载 PDF”按钮下载最近一期，右上角“往期”入口保存每一期的页面快照和独立 PDF。
PDF 使用专用两页版式：第一页为时评与六条快讯，第二页为两道作文题。

## GitHub Pages 更新方式

GitHub Actions 每两天抓取一轮公开新闻，生成一期快照、PDF 和往期目录，然后重新部署 Pages。
每期 PDF 会永久保存在 `issues/YYYY-MM-DD/`，最新一期的快捷下载位于 `downloads/latest.pdf`。

生成新一期时会读取往期快照，排除使用过的新闻链接和相似标题；同一篇时评不会被重复采用。
每期两道作文题由本期时评和新闻材料重新生成，避免沿用上一期原题。

## 本地预览

```bash
python3 serve.py --port 8080
```

访问 `http://localhost:8080`。本地服务启动时会抓取一次新闻，之后每 10 分钟更新，适合预览。

公开页面为静态文件，GitHub Pages 不会运行 Python 服务。

## 手动更新

```bash
python3 refresh_news.py \
  --hours 72 \
  --news-script /path/to/cn-news-pulse/scripts/news_pulse.py
```

## 生成一期及 PDF

```bash
python3 publish_issue.py
npm install
npx playwright install chromium
npm run render-pdf
```

## 发布

仓库推送到 GitHub 后，在仓库的 `Settings → Pages` 中选择 `GitHub Actions` 作为发布来源。之后每次推送或定时任务都会重新部署。

建议仓库名：`benzhoujian-weekly`。公开测试地址将是：

```text
https://guoweibo2013.github.io/benzhoujian-weekly/
```
