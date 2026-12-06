---
title: Resource Modules
source: https://docs.asterisk.org/Fundamentals/Asterisk-Architecture/Types-of-Asterisk-Modules/Resource-Modules/
system: asterisk
component: Fundamentals
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Resource Modules

Resources provide functionality to Asterisk that may be called upon at any time during a call, even while another application is running on the channel. Resources are typically used as asynchronous events such as playing hold music when a call gets placed on hold, or performing call parking.

Resource modules have file names that looks like **res\_xxxxx.so**, such as **res\_musiconhold.so**.

Resource modules can provide [Dialplan Applications](/Latest_API/API_Documentation/Dialplan_Applications) and [Dialplan Functions](/Latest_API/API_Documentation/Dialplan_Functions) even if those apps or functions don't have separate modules.
