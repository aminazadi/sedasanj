---
title: FreePBX Open Source - LoadConfig
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10518912/FreePBX+Open+Source+-+LoadConfig
system: freepbx
component: FreePBX Open Source - BMO Built-In Classes 12+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Loads and parses all asterisk configuration files into an associative array.

This is an internal class and therefore should NOT be referenced externally. Please use the proper functionality from within your module. See FreePBX Big Module Object (BMO) for more information

wide1800loadConfig('modules.conf');]]>

Alternatively you can load a file as so

wide1800

All data is accessed through public definitions:

wide1800PlainConfig;
$file->BaseConfig;
$file->ProcessedConfig;]]>

#### loadConfig()

wide1800

#### getRaw()

wide1800

#### getConfig()

wide1800
