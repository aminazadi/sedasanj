---
title: FAXOPT() - [res_fax]¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/FAXOPT/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# FAXOPT() - [res\_fax]

### Synopsis

Gets/sets various pieces of information about a fax session.

### Since

11.0.0

### Description

FAXOPT can be used to override the settings for a FAX session listed in *res\_fax.conf*, it can also be used to retrieve information about a FAX session that has finished eg. pages/status.

### Syntax

```
FAXOPT(item)
```

##### Arguments

- `item`

  - `ecm` - R/W Error Correction Mode (ECM) enable with 'yes', disable with 'no'.
  - `error` - R/O FAX transmission error code upon failure.
  - `filename` - R/O Filename of the first file of the FAX transmission.
  - `filenames` - R/O Filenames of all of the files in the FAX transmission (comma separated).
  - `headerinfo` - R/W FAX header information.
  - `localstationid` - R/W Local Station Identification.
  - `minrate` - R/W Minimum transfer rate set before transmission.
  - `maxrate` - R/W Maximum transfer rate set before transmission.
  - `modem` - R/W Modem type (v17/v27/v29).
  - `gateway` - R/W T38 fax gateway, with optional fax activity timeout in seconds (yes[,timeout]/no)
  - `faxdetect` - R/W Enable FAX detect with optional timeout in seconds (yes,t38,cng[,timeout]/no)
  - `pages` - R/O Number of pages transferred.
  - `rate` - R/O Negotiated transmission rate.
  - `remotestationid` - R/O Remote Station Identification after transmission.
  - `resolution` - R/O Negotiated image resolution after transmission.
  - `sessionid` - R/O Session ID of the FAX transmission.
  - `status` - R/O Result Status of the FAX transmission.
  - `statusstr` - R/O Verbose Result Status of the FAX transmission.
  - `t38timeout` - R/W The timeout used for T.38 negotiation.
  - `negotiate_both` - R/W Upon v21 detection allow gateway to send negotiation requests to both T.38 endpoints, and do not wait on the "other" side to initiate (yes|no)

### See Also

- [Dialplan Applications ReceiveFAX](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/ReceiveFAX)
- [Dialplan Applications SendFAX](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/SendFAX)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
