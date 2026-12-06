#!/usr/bin/env python3
"""Crawl Issabel Contact Center manual into pbx-wiki/issabel/."""
import argparse
import re
import time
from collections import deque
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
import yaml
from bs4 import BeautifulSoup
from markdownify import markdownify as md

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "issabel"
BASE = "https://ccmanual.issabel.com/"
RATE = 0.3


def fetch(url):
    r = requests.get(url, timeout=30, headers={"User-Agent": "pbx-wiki-fetcher/1.0"})
    r.raise_for_status()
    return r.text


def same_site(url):
    return urlparse(url).netloc == urlparse(BASE).netloc


def normalize(url):
    # strip fragments and trailing slash variations
    u = urlparse(url)
    path = u.path
    if not path.endswith("/") and "." not in path.split("/")[-1]:
        path = path + "/"
    return u._replace(fragment="", query="")._replace(path=path).geturl()


def extract_links(soup, page_url):
    links = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(page_url, a["href"])
        if same_site(href):
            links.add(normalize(href))
    return links


def pick_content(soup):
    for sel in [".vp-doc", "main .content", "main", "article", "div.theme-default-content"]:
        el = soup.select_one(sel)
        if el and el.get_text(strip=True):
            return el
    return soup.body


def url_to_path(url):
    p = urlparse(url).path.strip("/")
    if not p:
        p = "index"
    parts = [re.sub(r"[^A-Za-z0-9._-]", "-", x).strip("-") or "index" for x in p.split("/")]
    if not parts[-1].endswith(".md"):
        return Path(*parts) / "index.md" if parts[-1] else Path(*parts, "index.md")
    return Path(*parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-pages", type=int, default=2000)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    seen = set()
    q = deque([normalize(BASE)])
    seen.add(normalize(BASE))
    count = 0
    while q and count < args.max_pages:
        url = q.popleft()
        try:
            html = fetch(url)
            soup = BeautifulSoup(html, "lxml")
            title = (soup.find("h1") or soup.title)
            title = title.get_text(strip=True) if title else url
            content_el = pick_content(soup)
            for tag in content_el.select("nav, aside, footer, header, script, style"):
                tag.decompose()
            body_md = md(str(content_el), heading_style="ATX", bullets="-")
            body_md = re.sub(r"\n{3,}", "\n\n", body_md).strip() + "\n"
            fm = {
                "title": title,
                "source": url,
                "system": "issabel",
                "component": urlparse(url).path.strip("/").split("/")[0] or "root",
                "version": "all",
                "kind": "reference",
                "tags": [],
                "last_verified": time.strftime("%Y-%m-%d"),
            }
            fm_str = "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip() + "\n---\n\n"
            dest = OUT / url_to_path(url)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(fm_str + body_md, encoding="utf-8")
            count += 1
            if count % 25 == 0:
                print(f"fetched {count}")
            # enqueue new links
            for link in extract_links(soup, url):
                if link not in seen:
                    seen.add(link)
                    q.append(link)
            time.sleep(RATE)
            if args.limit and count >= args.limit:
                break
        except Exception as e:
            print(f"ERR {url}: {e}")
    print(f"done: {count}")


if __name__ == "__main__":
    main()
