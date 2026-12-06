---
title: Dialplan Function Modules
source: https://docs.asterisk.org/Fundamentals/Asterisk-Architecture/Types-of-Asterisk-Modules/Dialplan-Function-Modules/
system: asterisk
component: Fundamentals
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Dialplan Function Modules

Dialplan functions are somewhat similar to dialplan applications, but instead of doing work on a particular channel or call, they simply retrieve or set a particular setting on a channel, or perform text manipulation. For example, a dialplan function might retrieve the Caller ID information from an incoming call, filter some text, or set a timeout for caller input.

For more information on dialplan functions, see [Features](/Configuration/Features).

All dialplan function modules have file names that looks like **func\_xxxxx.so**, such as **func\_callerid.so**, however applications and functions can also be provided by the core and other modules. Modules like res\_musiconhold and res\_xmpp provide applications related to their own functionality.
