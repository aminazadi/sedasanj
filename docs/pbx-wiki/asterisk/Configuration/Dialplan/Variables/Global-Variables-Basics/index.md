---
title: Global Variables Basics
source: https://docs.asterisk.org/Configuration/Dialplan/Variables/Global-Variables-Basics/
system: asterisk
component: Configuration
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Global Variables Basics

Global variables are variables that don't live on one particular channel — they pertain to all calls on the system. They have global scope. There are two ways to set a global variable. The first is to declare the variable in the **[globals]** section of **extensions.conf**, like this:

|  |  |
| --- | --- |
| ``` 1 2 ``` | ``` [globals] MYGLOBALVAR=somevalue ``` |

You can also set global variables from dialplan logic using the **GLOBAL()** dialplan function along with the **Set()** application. Simply use the syntax:

|  |  |
| --- | --- |
| ``` 1 ``` | ``` exten=>6124,1,Set(GLOBAL(MYGLOBALVAR)=somevalue) ``` |

To retrieve the value of a global channel variable, use the same syntax as you would if you were retrieving the value of a channel variable.
