
import re
import time
from pathlib import Path
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SOURCE_URL = "https://www.callofduty.com/blog/modernwarfare4"
BASE_URL = "https://www.callofduty.com"
OUT = Path("docs/feed.xml")
MAX_ITEMS = 50

def clean_text(value):
    return re.sub(r"\s+", " ", value or "").strip()

def main():
    session = requests.Session()

    retry = Retry(
        total=4,
        connect=4,
        read=4,
        backoff_factor=3,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    session.mount("https://", HTTPAdapter(max_retries=retry))

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9"
    }

    print("Connecting to official MW4 blog...")

    response = session.get(
        SOURCE_URL,
        headers=headers,
        timeout=(20, 90)
    )

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    items = []
    seen = set()

    for anchor in soup.find_all("a", href=True):
        title = clean_text(anchor.get_text(" ", strip=True))
        href = urljoin(BASE_URL, anchor["href"])

        if not title or len(title) < 8:
            continue

        parsed = urlparse(href)

        if parsed.netloc not in (
            "www.callofduty.com",
            "callofduty.com"
        ):
            continue

        if "/blog/" not in parsed.path:
            continue

        if parsed.path.rstrip("/") == "/blog/modernwarfare4":
            continue

        if href in seen:
            continue

        parent = anchor
        card_text = ""

        for _ in range(8):
            if parent is None:
                break

            card_text = clean_text(
                parent.get_text(" ", strip=True)
            )

            if "MW4" in card_text.upper():
                break

            parent = parent.parent

        if "MW4" not in card_text.upper():
            continue

        if title.upper() in ("MW4", "MORE NEWS", "VIEW MORE"):
            continue

        seen.add(href)
        items.append((title, href))

    if not items:
        raise RuntimeError(
            "No MW4 articles found. Check the official blog HTML."
        )

    now = datetime.now(timezone.utc)

    entries = []

    for title, link in items[:MAX_ITEMS]:
        entries.append(f"""
    <item>
      <title>{escape(title)}</title>
      <link>{escape(link)}</link>
      <guid isPermaLink="true">{escape(link)}</guid>
      <description>{escape(title)} - Official MW4 news.</description>
      <pubDate>{format_datetime(now)}</pubDate>
    </item>""")

    OUT.parent.mkdir(parents=True, exist_ok=True)

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Call of Duty - Modern Warfare 4 Official News</title>
    <link>{SOURCE_URL}</link>
    <description>Official MW4 news and announcements.</description>
    <language>en</language>
    <lastBuildDate>{format_datetime(now)}</lastBuildDate>
{''.join(entries)}
  </channel>
</rss>
"""

    OUT.write_text(xml, encoding="utf-8")

    print(f"SUCCESS: {len(items[:MAX_ITEMS])} MW4 articles collected.")

if __name__ == "__main__":
    main()
