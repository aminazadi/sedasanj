---
title: FreePBX Open Source - WriteConfig
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355047/FreePBX+Open+Source+-+WriteConfig
system: freepbx
component: FreePBX Open Source - BMO Built-In Classes 12+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Writes configuration files.

This is an internal class and therefore should NOT be referenced externally. Please use the proper functionality from within your module. See FreePBX Big Module Object (BMO) for more information

wide1800 array(
                                'foo=>bar',
                                'line=>line',
                                'line=>line2'
                                )
            );
FreePBX::WriteConfig($files);
  
//Alternatively
$config = FreePBX::WriteConfig();
$config->writeConfigs($files);]]>

#### writeConfig()

wide1800

#### writeConfigs()

wide1800array(line, line, line), or [filename]=>string
 \*/
public function writeConfigs($array)  ]]>

#### getHeader()

wide1800
