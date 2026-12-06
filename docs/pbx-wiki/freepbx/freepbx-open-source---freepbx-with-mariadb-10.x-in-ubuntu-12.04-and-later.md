---
title: FreePBX Open Source - FreePBX with MariaDB 10.x in Ubuntu 12.04 and later
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10289221/FreePBX+Open+Source+-+FreePBX+with+MariaDB+10.x+in+Ubuntu+12.04+and+later
system: freepbx
component: FreePBX Open Source - Version 13.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Most of the available documentation suggests installing MariaDB 5.5 in Ubuntu FreePBX manual installs.  This not just a stability suggestion, but due to a bug in the MySQL ODBC that currently ships with Ubuntu, newer MariaDB releases may result in an unusable ODBC Connection which crashes Asterisk.

More on this bug can be found [here](http://askubuntu.com/questions/446483/how-to-investigate-mariadb-unixodbc-issue-further) and [here](http://bugs.mysql.com/bug.php?id=64105).

This bug will present itself on FreePBX systems with a Segmentation Fault in Asterisk when res\_odbc loads, due to the unusable ODBC Connection.  You can confirm this by running isql -v MySQL-asteriskcdrdb.  This will result in a `Floating point exception` error displayed.

The MariaDB folks have an ODBC connector available for download.  It is currently labeled "beta", and should be treated as such.  However, it does appear to work in production quite well.

**Download and Install:**

wide1800

Note: This comes with every disclaimer imaginable.  MariaDB 5.5 should be considered for production use.  However, if you have "accidentally" upgraded and found yourself with an unusable system, or wish to experiment, this should work just fine.
