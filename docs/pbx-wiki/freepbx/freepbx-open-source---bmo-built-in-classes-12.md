---
title: FreePBX Open Source - BMO Built-In Classes 12+
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10518871/FreePBX+Open+Source+-+BMO+Built-In+Classes+12
system: freepbx
component: FreePBX Open Source - FreePBX Big Module Object (BMO)
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

### Usage

All classes can be called with the quick constructor. This is a non destructive constructor.

wide1800->]]>

xample:

wide1800get('AMPWEBROOT');]]>

**Inside a BMO class**

wide1800FreePBX = $freepbx;
 
 
}
public function exampleMethod(){
    $data = $this->FreePBX->Module->method();
}]]>

**Single Call outside of a BMO class**

wide1800method();]]>

**Multiple calls outside of a BMO class**

wide1800Module->methodOne();
$data2 = $freepbx->Module->methodTwo();]]>

### Core Classes

true
