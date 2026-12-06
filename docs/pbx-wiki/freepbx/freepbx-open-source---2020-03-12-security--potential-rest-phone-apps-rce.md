---
title: 'FreePBX Open Source - 2020-03-12 SECURITY: Potential Rest Phone Apps RCE'
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/13369366/FreePBX+Open+Source+-+2020-03-12+SECURITY+Potential+Rest+Phone+Apps+RCE
system: freepbx
component: FreePBX Open Source - List of Securities Vulnerabilities (Legacy)
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

## SEC-2020-004

CVE ID: CVE-2020-10666

### Overview:

Remote execution vulnerabilities have been discovered in the ‘Rest Phone apps’ module for FreePBX 13, 14 and 15.

Discovered By:

Matthew Peterson

Impact:

- CVSS Base Score:7.4
- Impact Subscore:5.2
- Exploitability Subscore:2.2
- CVSS Temporal Score:6.7
- CVSS Environmental Score:35.6
- Modified Impact Subscore:2.3
- Overall CVSS Score:5.6

[AV:N/AC:H/PR:H/UI:N/S:U/C:N/I:H/A:H/E:P/RL:O/RC:C/CR:L/IR:L/AR:L/MAV:N/MAC:L/MPR:X/MUI:N/MS:U/MC:X/MI:L/MA:X](https://nvd.nist.gov/vuln-metrics/cvss/v3-calculator?vector=AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:H/A:H/E:P/RL:O/RC:C/CR:L/IR:L/AR:L/MAV:N/MAC:L/MPR:N/MUI:N/MS:U/MC:X/MI:L/MA:X&version=3.1)

### Vulnerable software and versions:

The versions listed below (or less than)

- restapps any version.

The following versions of fixes:

- > restapps v13.0.93.2
- > restapps v14.0.22.2
- > restapps v15.0.19.2

### Related Information

Official Bug ticket: <https://issues.freepbx.org/browse/FREEI-950>

### Further Details:

Remote execution vulnerabilities exist in the Restapps / Phone apps module. A URL variable could potentially get passed into an AMI command, allowing an RCE.

The Sangoma and FreePBX team has deemed this a major security issue. We strongly encourage all users of FreePBX Distro to upgrade to the latest version of the restapps module. This can be done from the Module Admin GUI or fwconsole. For more information on using Module Admin, please seePBX GUI - Module Admin User Guide .

Sangoma takes security seriously and requests that any future FreePBX security issue be reported at security@sangoma.com .
