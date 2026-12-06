---
title: Milliwatt() - [app_milliwatt]¶
source: https://docs.asterisk.org/Asterisk_23_Documentation/API_Documentation/Dialplan_Applications/Milliwatt/
system: asterisk
component: Asterisk_23_Documentation
version: '23'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Milliwatt() - [app\_milliwatt]

### Synopsis

Generates a 1004 Hz test tone at 0dbm (mu-law).

### Since

0.1.12

### Description

Generates a 1004 Hz test tone.

By default, this application does not provide a Milliwatt test tone. It simply plays a 1004 Hz tone, which is not suitable for performing a milliwatt test. The 'm' option should be used so that a real Milliwatt test tone is provided. This will include a 1 second silent interval every 10 seconds.

Previous versions of this application generated a constant tone at 1000 Hz. If for some reason you would prefer that behavior, supply the 'o' option to get the old behavior.

### Syntax

```
Milliwatt([options])
```

##### Arguments

- `options`

  - `m` - Generate a 1004 Hz Milliwatt test tone at 0dbm, with a 1 second silent interval. This option must be specified if you are using this for a milliwatt test line.
  - `o` - Generate a constant tone at 1000 Hz like previous version.

### Generated Version

This documentation was generated from Asterisk branch 23 using version GIT
