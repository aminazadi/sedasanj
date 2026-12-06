---
title: FreePBX Open Source - Time/Date Functions
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10617536/FreePBX+Open+Source+-+Time+Date+Functions
system: freepbx
component: FreePBX Open Source - 14 Planned Changes and Features
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

FreePBX 14 includes the ability to utilize date/time formats per user or globally. To support these options you will need to use the following functions:

### getDate

When passed a unix timestamp this function will return a formatted date string

wide1800getDate($timestamp);
7/10/2017]]>

You can also pass null to get the current date

wide1800getDate();
7/11/2017]]>

### getTime

When passed a unix timestamp this function will return a formatted time string

wide1800getTime($timestamp);
3:14 AM]]>

You can also pass null to get the current date

wide1800getTime();
7:01 AM]]>

### getDateTime

When passed a unix timestamp this function will return a formatted date/time string

wide1800getDateTime($timestamp);
Mon, Jul 10 2017 3:14 AM]]>

You can also pass null to get the current date/time

wide1800getDateTime();
Tue, Jul 11 2017 7:01 AM]]>

### getMoment

When passed a timestamp this function will return a moment PHP object. For more information see: <https://github.com/fightbulc/moment.php>

wide1800getMoment($timestamp);
$moment->getDay();
10]]>

You can also pass null to get the current moment object

wide1800getMoment();
$moment->getDay();
11]]>

### getLocale

Will return the current locale in the format of en\_US

wide1800getLocale();]]>
