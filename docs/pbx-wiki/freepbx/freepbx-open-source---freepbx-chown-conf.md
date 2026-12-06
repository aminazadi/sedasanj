---
title: FreePBX Open Source - FreePBX Chown Conf
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10289397/FreePBX+Open+Source+-+FreePBX+Chown+Conf
system: freepbx
component: FreePBX Open Source - FreePBX Development
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

An optional config file may be used to add or remove files from the freepbx chown process. If this file does not exist on your system you can add it manually.

### Blacklist format

#### Single item

item = /path/to/item

#### Directory and all subitems

directory = /path/to/directory

### Custom format

type = path,perms,owner,group

### Types:

[file: Singl](#)e file

dir: Single Directory strip executable bit for files

rdir: Recursive directory

execdir: Set permission for directory without stripping execute bit.

**/etc/asterisk/freepbx\_chown.conf**

wide1800
