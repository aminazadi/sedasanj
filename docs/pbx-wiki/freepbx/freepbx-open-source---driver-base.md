---
title: FreePBX Open Source - Driver Base
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093111/FreePBX+Open+Source+-+Driver+Base
system: freepbx
component: FreePBX Open Source - Filestore Module
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

This is the base class. This is in the module but you do not need to use implements.  Any of these may be called by the file store. If they are called. If the method id not implemented in the driver the calling class will throw an exception with the code 501.  If the driver doesn't exist the calling class will throw an exception error 404

wide1800
