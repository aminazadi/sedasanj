---
title: Answer()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Answer/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Answer()

### Synopsis

Answer a channel if ringing.

### Since

13.8.0

### Description

If the call has not been answered, this application will answer it. Otherwise, it has no effect on the call.

By default, Asterisk will wait for media for up to 500 ms, or the user specified delay, whichever is longer. If you do not want to wait for media at all, use the i option.

### Syntax

```
Answer([delay,[options]])
```

##### Arguments

- `delay` - Asterisk will wait this number of milliseconds before returning to the dialplan after answering the call.  
   The minimum is 500 ms. To answer immediately without waiting for media, use the i option.
- `options`

  - `i` - Answer the channel immediately without waiting for media.

### See Also

- [Dialplan Applications Hangup](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Hangup)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
