---
title: FreePBX Open Source - Adding Floating Right Nav to Your Module
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650032/FreePBX+Open+Source+-+Adding+Floating+Right+Nav+to+Your+Module
system: freepbx
component: FreePBX Open Source - FreePBX 13 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Please note that this is only available in FreePBX 13 and higher.

The FreePBX Floating Right Nav was added in version 13.0.4, to allow for consistency throughout FreePBX. To get started adding a floating right nav you can follow the steps below:

1. Add a getRightNavBar method to you module class

You're done! An example below takes table data and removed pagination so that there is a constant flow of data (for extensions).

**rnav.php**

wide1800|  |  |
| --- | --- |
]]>

rnav.php is then feed to getRightNav

wide1800
