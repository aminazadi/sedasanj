---
title: Mobile Channel Dialplan Hints
source: https://docs.asterisk.org/Configuration/Channel-Drivers/Mobile-Channel/Mobile-Channel-Dialplan-Hints/
system: asterisk
component: Configuration
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Mobile Channel Dialplan Hints

chan\_mobile supports 'device status' so you can do somthing like

```
exten => 1234,hint,SIP/30&Mobile/dave&Mobile/blackberry
```
