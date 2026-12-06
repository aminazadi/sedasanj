---
title: FreePBX Open Source - Hooking Calendar
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355216/FreePBX+Open+Source+-+Hooking+Calendar
system: freepbx
component: FreePBX Open Source - FreePBX 14 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## Form Controls

### Group list

**Example Calendar Group Dropdowm**

wide1800checkStatus('calendar'))?FreePBX::Calendar()->listGroups():array();
?>

$group) { ?>
              >

]]>

### Calendar list

### Timezone selects

**Example Timezone select form element**

wide1800

timezoneDrawSelect('timezone',$timezone); ?>

]]>

## Dialplan controls

FreePBX::Calendar()->ext\_calendar\_group\_variable($groupid,$timezone,$integer);

FreePBX::Calendar()->ext\_calendar\_group\_goto($groupid,$timezone,$true\_dest,$false\_dest);

FreePBX::Calendar()->ext\_calendar\_group\_execif($groupid,$timezone,$true,$false);

## Calendar Event Methods

/\*\*

- Gets the next event in a Calendar.
- @param str $groupid groupid id
- @return array the Found event or empty

\*/  
FreePBX::Calendar()->getNextEventByGroup($groupid,$timezone);

/\*\*

- Gets the next event in a Calendar.
- @param str $calendar calendar id
- @return array the Found event or empty

\*/  
FreePBX::Calendar()->getNextEvent($calendar,$timezone);

## Calendar Validation Method Calls
