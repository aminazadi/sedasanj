---
title: Bridging Modules
source: https://docs.asterisk.org/Fundamentals/Asterisk-Architecture/Types-of-Asterisk-Modules/Bridging-Modules/
system: asterisk
component: Fundamentals
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Bridging Modules

Beginning in Asterisk 1.6.2, Asterisk introduced a new method for bridging calls together. It relies on various bridging modules to control how the media streams should be mixed for the participants on a call. The new bridging methods are designed to be more flexible and more efficient than earlier methods.

Bridging modules have file names that look like **bridge\_xxxxx.so**, such as **bridge\_simple.so** and **bridge\_multiplexed.so**.
