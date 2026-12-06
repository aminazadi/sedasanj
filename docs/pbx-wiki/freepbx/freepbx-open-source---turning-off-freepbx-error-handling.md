---
title: FreePBX Open Source - Turning off FreePBX Error Handling
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650309/FreePBX+Open+Source+-+Turning+off+FreePBX+Error+Handling
system: freepbx
component: FreePBX Open Source - FreePBX Internals
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Some people may wish to turn off FreePBX's error logging capability and use the native error handler. You may do this by adding $bootstrap\_settings['freepbx\_error\_handler'] before requiring bootstrap.php in /etc/freepbx.conf. You can see an example below:

wide1800

Please note that if you have a module that is using bootstrap, you can do this before bootstrapping as show below:

wide1800
