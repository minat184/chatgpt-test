#!/usr/bin/env python3
"""指定URLから辿れるWebリソースを収集して表示するツール。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.request import Request, urlopen


class LinkParser(HTMLParser):
    """HTML内のリンク候補を抽出する。"""

    ATTRS = {
        "a": ("href",),
        "link": ("href",),
        "script": ("src",),
        "img": ("src", "srcset"),
        "source": ("src", "srcset"),
        "video": ("src",),
        "audio": ("src",),
        "iframe": ("src",),
    }

    def __init__(self) -> None:
        super().__init__()
        self.links: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        target_attrs = self.ATTRS.get(tag)
        if not target_attrs:
            return
        attr_map = dict(attrs)
        for attr in target_attrs:
            value = attr_map.get(attr)
            if not value:
                continue
            if attr == "srcset":
                for item in value.split(","):
                    candidate = item.strip().split(" ")[0]
                    if candidate:
                        self.links.add(candidate)
            else:
                self.links.add(value)


def normalize_url(base_url: str, raw_url: str) -> str:
    joined = urljoin(base_url, raw_url)
    clean, _ = urldefrag(joined)
    return clean


def fetch_text(url: str, timeout: int) -> tuple[str, str]:
    req = Request(url, headers={"User-Agent": "web-collect/1.0"})
    with urlopen(req, timeout=timeout) as res:
        content_type = res.headers.get("Content-Type", "")
        body = res.read()
    charset = "utf-8"
    match = re.search(r"charset=([\w\-]+)", content_type, re.IGNORECASE)
    if match:
        charset = match.group(1)
    text = body.decode(charset, errors="replace")
    return text, content_type


def same_domain(url: str, allowed_domain: str) -> bool:
    return urlparse(url).netloc == allowed_domain


def crawl(start_url: str, max_pages: int, timeout: int, same_host_only: bool) -> dict[str, list[str]]:
    parsed = urlparse(start_url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError("URLは http(s):// で始めてください。")

    queue: list[str] = [start_url]
    visited_pages: set[str] = set()
    all_resources: set[str] = set()
    host = parsed.netloc

    while queue and len(visited_pages) < max_pages:
        current = queue.pop(0)
        if current in visited_pages:
            continue
        visited_pages.add(current)

        try:
            html, content_type = fetch_text(current, timeout=timeout)
        except Exception:
            continue

        if "text/html" not in content_type.lower():
            all_resources.add(current)
            continue

        parser = LinkParser()
        parser.feed(html)
        page_links = {normalize_url(current, link) for link in parser.links}

        for link in page_links:
            if urlparse(link).scheme not in {"http", "https"}:
                continue
            if same_host_only and not same_domain(link, host):
                continue
            all_resources.add(link)
            if link not in visited_pages:
                queue.append(link)

    return {
        "start_url": [start_url],
        "visited_pages": sorted(visited_pages),
        "resources": sorted(all_resources),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Web上で取得できる可能性があるURLを収集して表示します。"
    )
    parser.add_argument("url", help="起点となるURL")
    parser.add_argument("--max-pages", type=int, default=30, help="クロールする最大ページ数")
    parser.add_argument("--timeout", type=int, default=10, help="HTTPタイムアウト秒")
    parser.add_argument(
        "--allow-external",
        action="store_true",
        help="外部ドメインも収集対象に含める",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = crawl(
            start_url=args.url,
            max_pages=args.max_pages,
            timeout=args.timeout,
            same_host_only=not args.allow_external,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
