# 本周见 · GitHub Pages 公开测试版

页面已收敛为三个板块：

1. 时评
2. 一周要闻快讯
3. 作文题

## GitHub Pages 更新方式

GitHub Actions 每 15 分钟抓取一次公开新闻，成功更新后提交数据并重新部署 Pages。GitHub 的定时任务可能延迟，因此这是准实时更新。

## 本地预览

```bash
python3 serve.py --port 8080
```

访问 `http://localhost:8080`。本地服务启动时会抓取一次新闻，之后每 10 分钟更新。

公开页面为静态文件，GitHub Pages 不会运行 Python 服务。

## 手动更新

```bash
python3 refresh_news.py \
  --hours 72 \
  --news-script /path/to/cn-news-pulse/scripts/news_pulse.py
```

## 发布

仓库推送到 GitHub 后，在仓库的 `Settings → Pages` 中选择 `GitHub Actions` 作为发布来源。之后每次推送或定时任务都会重新部署。

建议仓库名：`benzhoujian-weekly`。公开测试地址将是：

```text
https://guoweibo2013.github.io/benzhoujian-weekly/
```
