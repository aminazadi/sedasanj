---
title: ReceiveFAX() - [res_fax]¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ReceiveFAX/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# ReceiveFAX() - [res\_fax]

### Synopsis

Receive a FAX and save as a TIFF/F file.

### Since

11.0.0

### Description

This application is provided by res\_fax, which is a FAX technology agnostic module that utilizes FAX technology resource modules to complete a FAX transmission.

Session arguments can be set by the FAXOPT function and to check results of the ReceiveFAX() application.

- `FAXSTATUS` - Whether the fax transmission was successful

  - `SUCCESS`
  - `FAILURE`
- `FAXERROR` - Description of what caused the fax to fail

  - `MEMORY\_ERROR`
  - `CHANNEL PROBLEMS`
- `FAXSTATUSSTRING` - Detailed description of the status of the fax transmission
- `LOCALSTATIONID` - Local Station ID
- `REMOTESTATIONID` - Remote Station ID
- `FAXPAGES` - Number of pages in the fax
- `FAXBITRATE` - Bit rate of the fax transmission
- `FAXRESOLUTION` - Resolution of the fax document
- `FAXMODE` - Fax transmission mode

  - `AUDIO`
  - `T38`

### Syntax

```
ReceiveFAX(filename,[options])
```

##### Arguments

- `filename`
- `options`

  - `d` - Enable FAX debugging.
  - `f` - Allow audio fallback FAX transfer on T.38 capable channels.
  - `F` - Force usage of audio mode on T.38 capable channels.
  - `s` - Send progress Manager events (overrides statusevents setting in res\_fax.conf).

### See Also

- [Dialplan Applications SendFAX](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SendFAX)
- [Dialplan Functions FAXOPT](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/FAXOPT)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
