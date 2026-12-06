---
title: FreePBX Open Source - Build Single Asterisk Module
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10551461/FreePBX+Open+Source+-+Build+Single+Asterisk+Module
system: freepbx
component: FreePBX Open Source - Developer Corner Home
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

This is how to build a single asterisk module, so that you don't have to rebuild all of Asterisk on a FreePBX system for a single module

Please note that the the following must have been run previously on your system for this to work.

wide1800

Add this to the top of your C file:

wide1800

Then use this compile string

wide1800

Now link the objects

wide1800
