#!/usr/bin/env python3
"""Mirror FreePBX Open Source space (FP) from Sangoma Confluence KB."""
import argparse
import re
import time
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup
from markdownify import markdownify as md

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "freepbx"
BASE = "https://sangomakb.atlassian.net"
API = BASE + "/wiki/rest/api/content"
SPACE = "FP"
RATE = 0.5


def fetch_json(url, params=None):
    r = requests.get(url, params=params, timeout=60, headers={"Accept": "application/json"})
    r.raise_for_status()
    return r.json()


def all_pages():
    pages = []
    start = 0
    limit = 100
    while True:
        data = fetch_json(API, params={
            "spaceKey": SPACE, "limit": limit, "start": start,
            "expand": "body.storage,version,ancestors",
        })
        results = data.get("results", [])
        pages.extend(results)
        if len(results) < limit:
            break
        start += limit
        time.sleep(RATE)
    return pages


def slug(title):
    s = re.sub(r"[^A-Za-z0-9._-]", "-", title).strip("-").lower()
    return s or "page"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    pages = all_pages()
    if args.limit:
        pages = pages[: args.limit]
    print(f"pages: {len(pages)}")
    for i, p in enumerate(pages, 1):
        try:
            title = p["title"]
            html = p["body"]["storage"]["value"]
            soup = BeautifulSoup(html, "lxml")
            body_md = md(str(soup), heading_style="ATX", bullets="-")
            body_md = re.sub(r"\n{3,}", "\n\n", body_md).strip() + "\n"
            url = BASE + "/wiki" + p["_links"]["webui"]
            parent = (p.get("ancestors") or [{}])[-1].get("title", "root")
            fm = {
                "title": title,
                "source": url,
                "system": "freepbx",
                "component": parent,
                "version": "all",
                "kind": "reference",
                "tags": [],
                "last_verified": time.strftime("%Y-%m-%d"),
            }
            fm_str = "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip() + "\n---\n\n"
            dest = OUT / (slug(title) + ".md")
            dest.write_text(fm_str + body_md, encoding="utf-8")
            if i % 25 == 0:
                print(f"[{i}/{len(pages)}]")
            time.sleep(RATE)
        except Exception as e:
            print(f"ERR {p.get('title')}: {e}")
    print("done")


if __name__ == "__main__":
    main()
