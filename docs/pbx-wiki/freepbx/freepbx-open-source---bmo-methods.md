---
title: FreePBX Open Source - BMO Methods
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355204/FreePBX+Open+Source+-+BMO+Methods
system: freepbx
component: FreePBX Open Source - FreePBX 14 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

FreePBX::View()->drawClock($time, $tz, $id, $label, $errormsg)

All items are optional.

- $time int Unixtime, default NOW
- $tz string Timezone. Example: America/Phoenix, default php timezone
- $id string The id for the html element, default clock{randint}
- $label string What prefixes the time, default "Server time:"
- $errormsg string What displays if there is a javascript failure.
