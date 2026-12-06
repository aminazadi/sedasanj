---
title: FreePBX Open Source - Using FreePBX 17 with chan_sip
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/242581508/FreePBX+Open+Source+-+Using+FreePBX+17+with+chan_sip
system: freepbx
component: FreePBX Open Source - FreePBX 17
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

The Asterisk has long marked the deprecation of the chan\_sip channel driver and Asterisk 21 does not support chan\_sip at all. It’s also deprecated for FreePBX.

**Nobody should be using chan\_sip** at this point, there are tools available to convert your chan\_sip trunks and extensions to pjsip.

FreePBX 17.0 still has the legacy code to support chan\_sip, and the project will take steps going forward to not break anything, but the project is no longer testing and are certainly not writing or accepting new contributions to support chan\_sip

Using chan\_sip is **strongly** discouraged**.**

Steps to enable chan\_sip support in FreePBX 17

1. Start with a new FreePBX 17 install FreePBX Open Source - FreePBX 17 Installation
2. Post install downgrade asterisk to version 20 or earlier using the asterisk-version-switch script PBX Platforms - Changing Major Asterisk Versions on the Fly. Allow the downgrade process to complete.
3. In the FreePBX admin GUI, browse to Settings, Advanced Settings and locate the “SIP Channel Driver” option. In the drop down menu select ‘both’ and submit the change.
4. Browse to Settings, Asterisk SIP settings and review the pjsip and chan\_sip settings. Ensure that bind port settings between the two drivers and transports are correct and, if making changes, ensure there are no port conflicts. Review and update any other SIP config changes at this point as well.
5. Press the red Apply Config button and wait for it to complete.
6. Restart Asterisk (or restart the system).
7. You can confirm that chan\_sip has been enabled from the asterisk CLI:

    sip show settings
   Global Settings:
   ----------------
   UDP Bindaddress: 0.0.0.0:5160
   TCP SIP Bindaddress: Disabled
   TLS SIP Bindaddress: Disabled
   RTP Bindaddress: Disabled
   \* snip \*]]>
8. At this point, you can create/edit chan\_sip extensions and trunks as has historically been done in previous versions. Restoring a backup with chan\_sip settings should result in those chan\_sip extensions and/or trunks.
