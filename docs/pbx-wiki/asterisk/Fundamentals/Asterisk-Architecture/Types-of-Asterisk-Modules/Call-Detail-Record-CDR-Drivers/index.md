---
title: Call Detail Record (CDR) Drivers
source: https://docs.asterisk.org/Fundamentals/Asterisk-Architecture/Types-of-Asterisk-Modules/Call-Detail-Record-CDR-Drivers/
system: asterisk
component: Fundamentals
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# Call Detail Record (CDR) Drivers

CDR modules are used to store [Call Detail Records (CDR)](/Configuration/Reporting/Call-Detail-Records-CDR) in a variety of formats. Popular storage mechanisms include comma-separated value (CSV) files, as well as relational databases such as MySQL or PostgreSQL. Call detail records typically contain one record per call, and give details such as who made the call, who answered the call, the amount of time spent on the call, and so forth.

Call detail record modules have file names that look like **cdr\_xxxxx.so**, such as **cdr\_csv.so**. The recommended module to use for connecting to [CDR Storage Backends](/Configuration/Reporting/Call-Detail-Records-CDR/CDR-Storage-Backends) is **cdr\_adaptive\_odbc.so**.
