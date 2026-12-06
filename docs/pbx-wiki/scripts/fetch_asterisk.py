#!/usr/bin/env python3
"""Mirror docs.asterisk.org into pbx-wiki/asterisk/ as Markdown.

Usage:
    python fetch_asterisk.py [--limit N] [--versions 20,24] [--force]
"""
import argparse
import hashlib
import os
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "asterisk"
SITEMAP = "https://docs.asterisk.org/sitemap.xml"
BASE = "https://docs.asterisk.org/"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
RATE = 0.3

CONTENT_SELECTORS = [
    "article.md-content__inner",
    "article",
    "main .md-content__inner",
    "div.md-content__inner",
    "main",
]


def fetch(url, retries=3):
    for i in range(retries):
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "pbx-wiki-fetcher/1.0"})
            r.raise_for_status()
            return r.text
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(1.5 * (i + 1))


def sitemap_urls():
    xml = fetch(SITEMAP)
    root = ET.fromstring(xml)
    urls = []
    for u in root.findall("sm:url", NS):
        loc = u.findtext("sm:loc", default="", namespaces=NS)
        if loc:
            urls.append(loc.strip())
    return urls


def pick_content(soup):
    for sel in CONTENT_SELECTORS:
        el = soup.select_one(sel)
        if el and el.get_text(strip=True):
            return el
    return soup.body


def clean(el):
    for tag in el.select("nav, aside, .md-sidebar, .md-header, .md-footer, .md-toc, script, style, .headerlink"):
        tag.decompose()
    return el


def url_to_path(url):
    p = urlparse(url).path.strip("/")
    if not p:
        p = "index"
    # keep version segments as-is
    parts = p.split("/")
    # sanitize
    safe = []
    for part in parts:
        part = re.sub(r"[^A-Za-z0-9._-]", "-", part).strip("-") or "index"
        safe.append(part)
    if not safe[-1].endswith(".md"):
        # page dir -> index.md
        return Path(*safe) / "index.md"
    return Path(*safe)


def version_from_url(url):
    m = re.search(r"Asterisk_(\d+)_Documentation", url)
    if m:
        return m.group(1)
    if "Certified" in url:
        m = re.search(r"Certified_Asterisk_([\d.]+)", url)
        if m:
            return "certified-" + m.group(1)
    return "all"


def make_frontmatter(title, url, version):
    fm = {
        "title": title,
        "source": url,
        "system": "asterisk",
        "component": urlparse(url).path.strip("/").split("/")[0] or "root",
        "version": version,
        "kind": "reference",
        "tags": [],
        "last_verified": time.strftime("%Y-%m-%d"),
    }
    return "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip() + "\n---\n\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    urls = sitemap_urls()
    if args.limit:
        urls = urls[: args.limit]

    done = 0
    for i, url in enumerate(urls, 1):
        try:
            rel = url_to_path(url)
            dest = OUT / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists() and not args.force:
                # skip if unchanged by size check (cheap)
                pass
            html = fetch(url)
            soup = BeautifulSoup(html, "lxml")
            title = (soup.find("h1") or soup.title)
            title = title.get_text(strip=True) if title else url
            content_el = clean(pick_content(soup))
            body_md = md(str(content_el), heading_style="ATX", bullets="-")
            # collapse excessive blank lines
            body_md = re.sub(r"\n{3,}", "\n\n", body_md).strip() + "\n"
            fm = make_frontmatter(title, url, version_from_url(url))
            new = fm + body_md
            # write only if changed
            if dest.exists() and dest.read_text(encoding="utf-8") == new:
                pass
            else:
                dest.write_text(new, encoding="utf-8")
            done += 1
            if i % 50 == 0:
                print(f"[{i}/{len(urls)}] done={done}")
            time.sleep(RATE)
        except Exception as e:
            print(f"ERR {url}: {e}")
    print(f"Finished: {done}/{len(urls)}")


if __name__ == "__main__":
    main()
