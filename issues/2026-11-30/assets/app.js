(() => {
  const commentaryTopic = document.querySelector("#commentary-topic");
  const commentaryTitle = document.querySelector("#commentary-title");
  const commentaryLead = document.querySelector("#commentary-lead");
  const commentarySource = document.querySelector("#commentary-source");
  const commentaryAngles = document.querySelector("#commentary-angles");
  const newsGrid = document.querySelector("#brief-grid");
  const newsUpdated = document.querySelector("#news-updated");
  const issueRange = document.querySelector("#issue-range");
  const refreshIntervalMs = 10 * 60 * 1000;
  let lastRefresh = 0;

  const escapeHTML = (value = "") =>
    String(value).replace(/[&<>"']/g, (character) => {
      const entities = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
      };
      return entities[character];
    });

  const safeURL = (value = "") => {
    try {
      const url = new URL(value, window.location.href);
      return ["http:", "https:"].includes(url.protocol) ? url.href : "#";
    } catch {
      return "#";
    }
  };

  const formatTime = (value, includeYear = false) => {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "";
    const pad = (number) => String(number).padStart(2, "0");
    const datePart = includeYear
      ? `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`
      : `${date.getMonth() + 1}月${date.getDate()}日`;
    return `${datePart} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
  };

  function renderCommentary(commentary) {
    if (!commentary) return;
    if (commentaryTopic) commentaryTopic.textContent = commentary.topic || "最新时评";
    if (commentaryTitle) commentaryTitle.textContent = commentary.title || "";
    if (commentaryLead) commentaryLead.textContent = commentary.summary || "";

    if (commentarySource) {
      commentarySource.textContent = `来源：${commentary.source_name || "公开时评"}`;
      commentarySource.href = safeURL(commentary.source_url);
    }

    if (commentaryAngles && Array.isArray(commentary.angles)) {
      commentaryAngles.replaceChildren(
        ...commentary.angles.slice(0, 4).map((angle) => {
          const item = document.createElement("strong");
          item.textContent = angle;
          return item;
        })
      );
    }
  }

  function renderBriefs(briefs) {
    if (!newsGrid || !Array.isArray(briefs) || !briefs.length) return;

    newsGrid.innerHTML = briefs
      .slice(0, 6)
      .map(
        (brief) => `
          <article class="brief-card">
            <span class="brief-category">${escapeHTML(brief.category)}</span>
            <h3>
              <a href="${safeURL(brief.url)}" target="_blank" rel="noopener noreferrer">
                ${escapeHTML(brief.title)}
              </a>
            </h3>
            <p class="brief-summary">${escapeHTML(brief.summary)}</p>
            <div class="brief-comment">
              <span>短评</span>
              <p>${escapeHTML(brief.comment || "这条新闻为理解公共议题提供了一个新的观察入口。")}</p>
            </div>
            <div class="brief-source">
              <span>${escapeHTML(brief.source)}</span>
              <time datetime="${escapeHTML(brief.published_at)}">${formatTime(brief.published_at)}</time>
            </div>
          </article>
        `
      )
      .join("");
  }

  function render(data) {
    if (!data) return;
    renderCommentary(data.commentary);
    renderBriefs(data.briefs);
    if (issueRange && data.generated_at) {
      const end = new Date(data.generated_at);
      const start = new Date(end.getTime() - 6 * 24 * 60 * 60 * 1000);
      issueRange.textContent = `${start.getMonth() + 1}.${start.getDate()}—${end.getMonth() + 1}.${end.getDate()}`;
      issueRange.dateTime = data.generated_at.slice(0, 10);
    }
    if (newsUpdated && data.generated_at) {
      newsUpdated.innerHTML = `<i aria-hidden="true"></i>${formatTime(data.generated_at, true)} 更新`;
    }
    lastRefresh = Date.now();
  }

  function loadLiveData() {
    const script = document.createElement("script");
    script.src = `./assets/live-data.js?v=${Date.now()}`;
    script.onload = () => {
      render(window.__BENZHOUJIAN_LIVE__);
      script.remove();
    };
    document.head.append(script);
  }

  render(window.__BENZHOUJIAN_LIVE__);

  window.setInterval(loadLiveData, refreshIntervalMs);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && Date.now() - lastRefresh > refreshIntervalMs) {
      loadLiveData();
    }
  });
})();
