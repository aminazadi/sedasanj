---
title: FreePBX Open Source - Uninstalling FreePBX
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/9732160/FreePBX+Open+Source+-+Uninstalling+FreePBX
system: freepbx
component: FreePBX Open Source - Installing FreePBX GUI Manually (Experts Only)
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

These Steps will completely erase your FreePBX settings. There is NO going back. Please make note of this and make the required backups

To uninstall FreePBX 2.11 from a machine, access the machine using the Linux command prompt:

Find and locate the ./install\_amp file. Or redownload from SVN. And simply run this command.

wide1800

Alternatively To Manually uninstall FreePBX from a CentOS machine follow the below steps, access the machine using the Linux command prompt:

1.  Drop the tables from MySQL.  Access the MySQL command line interface by typing:

wide1800

Then instruct MySQL to drop the asterisk and asteriskcdr databases by typing:

wide1800

and then

wide1800

and then type

wide1800

to exit from the MySQL command line.

2.  Delete the FreePBX related files by issuing the following commands:

wide1800
