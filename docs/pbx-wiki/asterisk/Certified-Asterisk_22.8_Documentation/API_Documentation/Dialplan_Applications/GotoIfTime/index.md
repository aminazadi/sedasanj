---
title: GotoIfTime()¶
source: https://docs.asterisk.org/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/GotoIfTime/
system: asterisk
component: Certified-Asterisk_22.8_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# GotoIfTime()

### Synopsis

Conditional Goto based on the current time.

### Since

13.8.0

### Description

This application will set the context, extension, and priority in the channel structure based on the evaluation of the given time specification. After this application completes, the pbx engine will continue dialplan execution at the specified location in the dialplan. If the current time is within the given time specification, the channel will continue at *labeliftrue*. Otherwise the channel will continue at *labeliffalse*. If the label chosen by the condition is omitted, no jump is performed, and execution passes to the next instruction. If the target jump location is bogus, the same actions would be taken as for 'Goto'. Further information on the time specification can be found in examples illustrating how to do time-based context includes in the dialplan.

### Syntax

```
GotoIfTime(times,weekdays,mdays,months,[timezone]?[labeliftrue:[labeliffalse]])
```

##### Arguments

- `condition`

  - `times` **required**
  - `weekdays` **required**
  - `mdays` **required**
  - `months` **required**
  - `timezone`
- `destination`

  - `labeliftrue` - Continue at *labeliftrue* if the condition is true. Takes the form similar to Goto() of [[context,]extension,]priority.
  - `labeliffalse` - Continue at *labeliffalse* if the condition is false. Takes the form similar to Goto() of [[context,]extension,]priority.

### See Also

- [Dialplan Applications GotoIf](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/GotoIf)
- [Dialplan Applications Goto](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Applications/Goto)
- [Dialplan Functions IFTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/IFTIME)
- [Dialplan Functions TESTTIME](/Certified-Asterisk_22.8_Documentation/API_Documentation/Dialplan_Functions/TESTTIME)

### Generated Version

This documentation was generated from Asterisk branch certified/22.8 using version GIT
