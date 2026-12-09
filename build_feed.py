#!/usr/bin/env python3
"""Build an RSS feed containing only posts tagged MW4 on the official Call of Duty blog."""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlparse
import re
import requests
from bs4 import BeautifulSoup

SOURCE_URL = "https://www.callofduty.com/blog/modernwarfare4"
BASE_URL = "https://www.callofduty.com"
OUT = Path("docs/feed.xml")
MAX_ITEMS = 50

def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()

def main() -> None:
    response = requests.get(
        SOURCE_URL,
        headers={"User-Agent": "MW4-Community-RSS/1.0 (+https://github.com/)"},
        timeout=30,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    items = []
    seen = set()

    # The MW4 landing page lists articles and displays their MW4 tag.
    # Inspect each article link and its nearby card text to avoid other COD games.
    for anchor in soup.find_all("a", href=True):
        title = clean_text(anchor.get_text(" ", strip=True))
        href = urljoin(BASE_URL, anchor["href"])

        if not title or len(title) < 8:
            continue
        parsed = urlparse(href)
        if parsed.netloc not in ("www.callofduty.com", "callofduty.com"):
            continue
        if "/blog/" not in parsed.path or parsed.path.rstrip("/") == "/blog/modernwarfare4":
            continue
        if href in seen:
            continue

        card_text = ""
        parent = anchor
        for _ in range(6):
            if parent is None:
                break
            card_text = clean_text(parent.get_text(" ", strip=True))
            if "MW4" in card_text.upper():
                break
            parent = parent.parent

        if "MW4" not in card_text.upper():
            continue

        # Avoid navigation/search links and labels.
        if title.upper() in {"MW4", "MORE NEWS", "VIEW MORE"}:
            continue

        seen.add(href)
        items.append((title, href))

    if not items:
        raise RuntimeError(
            "No MW4 articles were detected. The official site may have changed its HTML; "
            "check the Actions log before relying on this feed."
        )

    now = datetime.now(timezone.utc)
    entries = []
    for title, link in items[:MAX_ITEMS]:
        entries.append(f"""    <item>
      <title>{escape(title)}</title>
      <link>{escape(link)}</link>
      <guid isPermaLink="true">{escape(link)}</guid>
      <description>{escape(title)} — Official Call of Duty MW4 news.</description>
      <pubDate>{format_datetime(now)}</pubDate>
    </item>""")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Call of Duty — Modern Warfare 4 Official News</title>
    <link>{SOURCE_URL}</link>
    <description>Official Call of Duty articles listed on the Modern Warfare 4 blog page.</description>
    <language>en</language>
    <lastBuildDate>{format_datetime(now)}</lastBuildDate>
{chr(10).join(entries)}
  </channel>
</rss>
"""
    OUT.write_text(xml, encoding="utf-8")
    print(f"Wrote {len(items[:MAX_ITEMS])} MW4 entries to {OUT}")

if __name__ == "__main__":
    main()
