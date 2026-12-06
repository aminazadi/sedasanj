---
title: FreePBX Open Source - Global Functions in 12 and Higher
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355089/FreePBX+Open+Source+-+Global+Functions+in+12+and+Higher
system: freepbx
component: FreePBX Open Source - FreePBX 12 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Global Functions

**Table of Contents**

These functions can be used throughout FreePBX to obtain relevant data. Click below to see more about each function:

## Check if a BMO module class has a callable method

Check if a BMO module class has a callable method, will check status of said module first before checking on it

wide1800moduleHasMethod($module, $method);]]>

## Get all modules that have method

Get an array of all BMO modules that have said method

wide1800getModulesByMethod($method);]]>

## Check status

Check the status of said module to see if it is said state.

The 5 states are as follows:

- MODULE\_STATUS\_NOTINSTALLED
- MODULE\_STATUS\_DISABLED
- MODULE\_STATUS\_ENABLED
- MODULE\_STATUS\_NEEDUPGRADE
- MODULE\_STATUS\_BROKEN

wide1800checkStatus($modname,$status=MODULE\_STATUS\_ENABLED);]]>

## Get signature of Module

Get the signature status of Module

wide1800getSignature($modulename,$cached=true);]]>

## Parse Module XML

Get the module XML of module as a simpleXML object

wide1800getXML($modname = false);]]>
