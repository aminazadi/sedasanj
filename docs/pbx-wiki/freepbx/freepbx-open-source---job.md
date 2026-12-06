---
title: FreePBX Open Source - Job
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650144/FreePBX+Open+Source+-+Job
system: freepbx
component: FreePBX Open Source - BMO Built-In Classes 14+
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

Job Class. This supersedes using crontab directly and provides a centralized interface for executing cron like commands.

wide1800getAll();]]>

If you use this to add Jobs with the correct module rawname as the first parameter during uninstallation of the module the jobs will be uninstalled, additionally enabling and/or disabling a module will enable or disable it's associated jobs

## Console Commands

wide1800

### List

List all jobs

wide1800

### Enable

Enable a specific job

wide1800

### Disable

Disable a specific job

wide1800

### Run

Run a specific job

wide1800

or run all jobs

wide180000:00-01:00|sun-sat|1|\* is not now
TIME MATCHED: False (INUSE)
BLF MODE: False (INUSE)
Privilege: Command
Changing TC1 to INUSE
 
 
Done
Running dashboard::scheduler...Done
Running pagingpro::scheduler...Done]]>

### Force

Force run even if disabled or not the right time

wide1800

## Function Calls

### getAll()

Get All Jobs

wide1800

### getAllEnabled()

Get all enabled jobs

wide1800

### addCommand()

Add/Update Job CLI Command

wide1800

### addClass()

Add/Update a Job Class

wide1800

### remove()

Remove a job by modulename and jobname

wide1800

### removeAllByModule()

Remove all jobs by module rawname

wide1800

### setEnabled()

Toggle Enabled on a job

wide1800

### setEnabledByModule()

Set Enabled by Module Rawname

wide1800

### updateSchedule()

Update the schedule of a job that already exists

wide1800
