# PBX Documentation Wiki — AI-Ready Knowledge Base

A curated, AI-optimized mirror of the **official documentation** for:

- **Asterisk** (https://docs.asterisk.org/)
- **FreePBX** (Sangoma KB — https://sangomakb.atlassian.net/wiki/spaces/FP)
- **Issabel** (https://ccmanual.issabel.com/)

Built for use as a retrieval source (RAG) by AI agents and developers working on
PBX/telephony projects (e.g. SedaSanj recording pipeline).

## Status

- **Scaffold + curated seed pages:** shipped in this commit.
- **Full mirror (7,600+ Asterisk pages + FreePBX + Issabel):** run the fetcher
  script in `scripts/` (see below). A full mirror is *not* committed because it
  would add tens of thousands of files; run it locally to populate.

## Directory layout

```
pbx-wiki/
├── README.md                 # this file
├── .meta/
│   ├── schema.md             # YAML frontmatter schema
│   └── sources.yaml          # source URLs + crawl rules
├── asterisk/                 # docs.asterisk.org mirror (by section)
├── freepbx/                  # Sangoma KB mirror
├── issabel/                  # ccmanual.issabel.com mirror
├── shared/                   # cross-cutting topics (recording, SIP, RTP, ...)
└── scripts/
    ├── fetch_asterisk.py
    ├── fetch_freepbx.py
    ├── fetch_issabel.py
    └── requirements.txt
```

## Metadata schema (YAML frontmatter)

Every page starts with:

```yaml
---
title: "Page title"
source: "https://docs.asterisk.org/..."
system: "asterisk"          # asterisk | freepbx | issabel | shared
component: "Configuration"  # top-level section
version: "20"               # asterisk version, freepbx version, or "all"
kind: "concept"             # concept | reference | howto | api | troubleshooting
tags: [pjsip, channels]
last_verified: "2026-12-05"
---
```

## AI / RAG usage notes

- Files are small, one topic per file, with stable paths → ideal for chunking.
- Cross-references use relative Markdown links.
- Code blocks are fenced with language tags.
- Identifiers, error codes, and log messages stay in English; prose is English.
- Do not edit seeded pages by hand to "improve" facts — re-run the fetcher
  to refresh from upstream.

## Completing the full mirror

```bash
cd docs/pbx-wiki
pip install -r scripts/requirements.txt
python scripts/fetch_asterisk.py   # ~7,600 pages
python scripts/fetch_freepbx.py    # Confluence space export
python scripts/fetch_issabel.py    # crawl ccmanual.issabel.com
```

Each script is idempotent and writes only changed files.

## Verification

After fetching, run:

```bash
python scripts/verify.py   # checks frontmatter, broken links, empty files
```
