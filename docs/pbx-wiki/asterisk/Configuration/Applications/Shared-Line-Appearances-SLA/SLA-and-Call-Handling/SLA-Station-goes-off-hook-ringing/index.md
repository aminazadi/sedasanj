---
title: SLA Station goes off hook (ringing)
source: https://docs.asterisk.org/Configuration/Applications/Shared-Line-Appearances-SLA/SLA-and-Call-Handling/SLA-Station-goes-off-hook-ringing/
system: asterisk
component: Configuration
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# SLA Station goes off hook (ringing)

When a station goes off hook while it is ringing, it should simply answer the call that had been initiated to it to make it ring. Once the station has answered, Asterisk will figure out which trunk to connect it to. It will connect it to the highest priority trunk that is currently ringing. Trunk priority is determined by the order that the trunks are listed in the station entry in sla.conf.
