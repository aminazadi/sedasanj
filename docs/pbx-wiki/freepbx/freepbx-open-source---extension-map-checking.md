---
title: FreePBX Open Source - Extension Map Checking
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584399/FreePBX+Open+Source+-+Extension+Map+Checking
system: freepbx
component: FreePBX Open Source - 2.11 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

FreePBX 2.11 and higher use javascript to check that extension are unique. Currently they check the following:

- The element is an **input** has a class of **extdisplay**
- The element is an **input**, with a type of **text** and name of **extension**
- The element is an **input**, with a type of **text** and name of **extdisplay**
- The element is an **input**, with a type of **text** and name of **account**

In the case where you have an input setup with the above rules but do not want to check the extension against the extension map, you can a data parameter to the **input** field. For example:

**modules/core/page.did.php**

wide1800]]>

would become

**modules/core/page.did.php**

wide1800]]>
