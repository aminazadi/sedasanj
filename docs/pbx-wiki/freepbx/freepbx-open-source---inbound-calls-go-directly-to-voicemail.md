---
title: FreePBX Open Source - Inbound calls go directly to voicemail
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/11993308/FreePBX+Open+Source+-+Inbound+calls+go+directly+to+voicemail
system: freepbx
component: FreePBX Open Source - Troubleshooting
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

If you are having problems with inbound calls going directly to voicemail please review the following. Typically calls going directly to voicemail is a result of a phone being on DND or not registered.

- **Is Do Not Disturb on?**

  - Check DND.  Make sure the phone is not on DND.  You can dial the DND toggle feature code which by default  is \*76.  This will verify that either DND is on or off
- **Is the Phone Registered?**

  - Log into the Admin GUI and click on the Asterisk Info Module .  You should see a screen like below.  On the right side click on the Peers Options
  - Now you should see a screen like below and you can scroll down to the extension your are looking for and check the status to make sure it shows OK.   If it does not show OK this usually means the phone is not registered.
