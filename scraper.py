import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md

ZENDESK_URL = "https://support.optisigns.com/api/v2/help_center/articles.json"
ARTICLES_DIR = Path("data/articles")


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return slug or "article"


def fetch_articles(limit: int = 40) -> list[dict]:
    articles: list[dict] = []
    url: str | None = ZENDESK_URL
    params: dict | None = {"per_page": min(limit, 100)}

    while url and len(articles) < limit:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        articles.extend(payload.get("articles", []))
        url = payload.get("next_page")
        params = None

    return articles[:limit]


def html_to_markdown(title: str, html_body: str, html_url: str) -> str:
    soup = BeautifulSoup(html_body or "", "html.parser")
    for tag in soup.select("nav, header, footer, script, style, iframe, noscript"):
        tag.decompose()
    body_md = md(str(soup), heading_style="ATX").strip()
    return f"# {title}\n\nArticle URL: {html_url}\n\n{body_md}\n"


def scrape_to_files(limit: int = 40) -> list[dict]:
    ARTICLES_DIR.mkdir(parents=True, exist_ok=True)
    raw_articles = fetch_articles(limit=limit)
    results: list[dict] = []

    for art in raw_articles:
        art_id = str(art["id"])
        title = art.get("title") or art_id
        html_url = art.get("html_url") or ""
        slug = slugify(title)
        filename = f"{slug}-{art_id}.md"
        filepath = ARTICLES_DIR / filename

        content = html_to_markdown(title, art.get("body") or "", html_url)
        filepath.write_text(content, encoding="utf-8")

        results.append(
            {
                "id": art_id,
                "title": title,
                "url": html_url,
                "path": str(filepath),
                "content": content,
            }
        )

    return results


if __name__ == "__main__":
    items = scrape_to_files(limit=40)
    print(f"Scraped {len(items)} articles -> {ARTICLES_DIR}")
    if len(items) < 30:
        raise SystemExit(1)
