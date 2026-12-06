---
title: FreePBX Open Source - Asterisk Log Files
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/11829392/FreePBX+Open+Source+-+Asterisk+Log+Files
system: freepbx
component: FreePBX Open Source - Technical Notes & Resources
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Log file location

Asterisk log files are located in the directory /var/log/asterisk. There are a variety of different types of log files, generally one file per day going back a certain number of days.

The "full" log is the most detailed, describing each call in great detail.

# Working with log files

- The FreePBX web GUI can be used to view these log files – see Asterisk Logfiles
- For more detailed log file analysis, the grep command line tool is helpful
- Another tool helpful in call analysis are call display reports, especially clicking on a call's System Unique ID number to see the Call Event Log breakdown for that particular call – see CDR Reports Module

# Configure log file history retention

- see Configure Asterisk log file retention

# Other log files to note

- The system log file in /var/log/messages has TFTP server log information, which can be helpful troubleshooting phone configuration – see View TFTP requests from phones
- The log file /var/spool/mail/asterisk logs e-mail sending activity
