---
title: FreePBX Open Source - Global Functions in 13 and Higher
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355109/FreePBX+Open+Source+-+Global+Functions+in+13+and+Higher
system: freepbx
component: FreePBX Open Source - FreePBX 13 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Global Functions

These functions can be used throughout FreePBX to obtain relevant data. Click below to see more about each function:

## Load all Function.inc.php files from modules that are active and/or are licensed

Load all old function.inc.php files into memory. Can be used in strictly BMO functions

wide1800loadAllFunctionsInc();]]>

## Load single Function.inc.php file from module that is active and/or is licensed

Load old function.inc.php file into memory. Can be used in strictly BMO functions

wide1800loadFunctionsInc('modulerawname');
FreePBX::Modules()->loadFunctionsInc('core');]]>
