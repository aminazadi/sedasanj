---
title: FreePBX Open Source  - Global Functions in 2.10 and Higher
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584387/FreePBX+Open+Source+-+Global+Functions+in+2.10+and+Higher
system: freepbx
component: FreePBX Open Source - 2.10 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

61falselistfalse

# Global Functions

These functions can be used throughout FreePBX to obtain relevant data. Click below to see more about each function:

## Get the Asterisk Version

Used to get the Version of Asterisk

wide1800

Example:

wide1800

## Get the FreePBX Version

Used to get the Version of FreePBX (Which is the Framework Version)

wide1800

## Get the FreePBX Framework Version (Depreciated in favor of FreePBX Version)

Used to get the Framework Version of FreePBX

wide1800

## Compare Two 'Version' Strings (2.11.0 vs 2.11.1)

Compare two versions of software, with special FreePBX nomenclature assumed.

wide1800, gt, >=, ge, ==, =, eq, !=, <>, ne respectively.
 \* @return mixed returns -1 if the first version is lower than the second,
 \*               0 if they are equal, and 1 if the second is lower.
 \*               When using the optional operator argument, the function will
 \*               return TRUE if the relationship is the one specified by the
 \*               operator, FALSE otherwise.
 \*/ 
version\_compare\_freepbx($version1, $version2, $op = null);]]>

Example:

wide1800

## Send Message to Log

FreePBX Logging facility to FILE or syslog

this is not the same as the dbug() function!

wide1800

## Generate Debug Message

FreePBX Debugging function, you can view the messages output by this function by running (On the CLI): amportal a dbug

wide1800

## Generate FreePBX Die Message

Throws a PHP DIE message from FreePBX

wide1800

## Show "Apply Changes" (Need Reload) Button

Tell the user we need to apply changes and reload Asterisk

wide1800

## Check if "Apply Changes" (Need Reload) flag is set

Check to see if Apply Changes/Need Reload flag has been set

wide1800

## Locate System Application

returns the absolute path to a system application

wide1800

## Recursively Remove a Directory

Recursively remove a directory

wide1800
