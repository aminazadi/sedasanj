---
title: FreePBX Open Source - Cron
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10518892/FreePBX+Open+Source+-+Cron
system: freepbx
component: FreePBX Open Source - BMO Built-In Classes 12+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

This class should not be used in FreePBX 14.0.12 or 15.0.12 or higher. You should use the centralized Job class instead.

Cron Class. Adds and removes entries to Crontab, usually as the Asterisk user

wide1800getAll();]]>

## Function Calls

#### getAll()

Returns an array of all the lines for the user

wide1800

#### checkLine()

Checks if the line exists exactly as is in this users crontab

wide1800

#### addLine()

Add the line given to this users crontab

wide1800

#### remove()

Remove the line given (if it exists) from this users cronttab.

Note: this will only remove the first if there's a duplicate.

wide1800

#### removeLine()

Alias of the function below, removing a line

wide1800

#### add()

Add an entry to Cron. Takes either a direct string, or an array

wide1800 "/bin/command/to/run",  "minute" => "1"), // Runs command at 1 minute past the hour, every hour
 \*    array("command" => "/bin/command/to/run", "magic" => "@hourly"), // Runs it hourly
 \*    "\* \* \* \* \* /bin/command/to/run",
 \*    array("@monthly /bin/command/to/run"), // Runs it monhtly
 \*  )
 \*
 \* See the end of 'man 5 crontab' for the extension commands you can use.
 \* crontab does sanity checking when importing a crontab. If this is throwing an exception
 \* about being unable to add an entry,check the error file /tmp/cron.error for reasons.
 \*/
public function add() {}]]>

#### removeAll()

Removes all reference of $cmd in cron

wide1800
