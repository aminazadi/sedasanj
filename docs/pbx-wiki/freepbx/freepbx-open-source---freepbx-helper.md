---
title: FreePBX Open Source - FreePBX Helper
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10682887/FreePBX+Open+Source+-+FreePBX+Helper
system: freepbx
component: FreePBX Open Source - FreePBX Big Module Object (BMO)
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

wide1800

## FreePBX\_Helper provides

- Self Helper
- DB Helper (PDO)
- Request\_Helper

## Additional Variables

You should not add a \_\_construct method when extending FreePBX\_Helpers

| **Variable** | **Description** |
| --- | --- |
| $this->db; | PDO with MySQL/MariaDB Database |
| $this->FreePBX | FreePBX BMO object |
