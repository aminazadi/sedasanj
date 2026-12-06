---
title: FreePBX Open Source - Backup Refactor
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/11698177/FreePBX+Open+Source+-+Backup+Refactor
system: freepbx
component: FreePBX Open Source - 15 Planned Changes and Features
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

[~~FREEPBX-12322~~](https://issues.freepbx.org/browse/FREEPBX-12322) - Rework backup to better handle backup/restore between versions **CLOSED**

## Backup from the floor up.

Backup has gitten a bit long in the tooth and is a patchwork mess that makes it sometimes difficult or impossible to add features or fix bugs.

## Goals

- Move backup/restore scripts to fwconsole. Add additional cli functionality such as list (handy when manually running from the CLI)
- Create a new module Filesystem which allows modular file system addition. Backup will hook in to this for storage. Make this hookable (mock filesystem from other modules)

  - Local
  - (S)FTP
  - SSH
  - Email (write only)
  - S3
  - Sangoma backup API?
- Non breaking, must be able to migrate current jobs and use old backup files.
- Consider hooking calendar for schedules
- Consider sysadmin hooks to allow root stuff
- Consider manual sources (such as custom mysql tables)
- General feature parody

## Additional Resources

true
