---
title: "FreePBX Overview"
source: "https://sangomakb.atlassian.net/wiki/spaces/FP"
system: "freepbx"
component: "root"
version: "all"
kind: "concept"
tags: [freepbx, pbx, sangoma, modules, gui]
last_verified: "2026-12-05"
---

# FreePBX Overview

FreePBX is an open-source (GPL) web-based GUI for managing Asterisk. It is
maintained/sponsored by Sangoma. A FreePBX system = Linux + Asterisk + FreePBX
modules + MariaDB + Apache.

## Architecture

- **BMO (Bootstrap Module Object)**: module framework; each module is a PHP class.
- **Modules**: installable units (Core, Voicemail, IVR, Queues, Ring Groups, ...).
- **Dialplan generation**: FreePBX generates `extensions.conf`/`extensions_additional.conf`
  from DB settings via `retrieve_conf` / `fwconsole reload`.
- **Database**: `asterisk` DB holds config; `asteriskcdrdb` holds CDR.

## Key commands

- `fwconsole reload` — regenerate dialplan & reload Asterisk.
- `fwconsole moduleadmin` — install/upgrade modules.
- `fwconsole chown` — fix file ownership.
- `fwconsole backup` / `restore`.
- `amportal` (legacy) replaced by `fwconsole`.

## Versions

- FreePBX 15, 16, 17 (current). 17 runs on Debian 12.
- Support matrix: see official versions page.

## Module types

- Core modules (bundled), commercial modules (Sangoma), community modules.
- Custom modules live under `/var/www/html/admin/modules/<name>`.

## Recording integration

FreePBX's "Call Recording" module controls MixMonitor via dialplan hooks.
Custom modules (like recuploader) should hook into the recording post-process
pipeline or listen to AMI events, not patch signed modules directly.

## Official references

- https://www.freepbx.org/
- https://sangomakb.atlassian.net/wiki/spaces/FP
- https://wiki.freepbx.org/
