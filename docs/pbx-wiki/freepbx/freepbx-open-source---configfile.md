---
title: FreePBX Open Source - ConfigFile
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10682854/FreePBX+Open+Source+-+ConfigFile
system: freepbx
component: FreePBX Open Source - BMO Built-In Classes 12+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Add and remove Entries from Asterisk Configuration Files.

This is an internal class and therefore should NOT be referenced externally. Please use the proper functionality from within your module. See FreePBX Big Module Object (BMO) for more information

wide1800ConfigFile('modules.conf')->addEntry('modules',array('noload = pbx\_gtkconsole.so'));]]>

#### addEntry()

wide1800

##### Example

wide1800ConfigFile('modules.conf')->addEntry('section',array('foo = bar'));]]>

Would Generate:

wide1800wide1800ConfigFile('modules.conf')->addEntry('foo','bar');]]>

Would Generate:

wide1800

#### removeEntry()

wide1800
