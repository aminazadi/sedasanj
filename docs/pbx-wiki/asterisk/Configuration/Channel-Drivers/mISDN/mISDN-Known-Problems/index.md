---
title: mISDN Known Problems
source: https://docs.asterisk.org/Configuration/Channel-Drivers/mISDN/mISDN-Known-Problems/
system: asterisk
component: Configuration
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# mISDN Known Problems

- Q: I cannot hear any tone after a successful CONNECT to the other end.
- A: You forgot to load mISDNdsp, which is now needed by chan\_misdn for switching and DTMF tone detection.
