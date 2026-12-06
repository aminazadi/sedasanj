---
title: FreePBX Open Source - FreePBX Open Source - Example systemd startup script
  for FreePBX
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10092706/FreePBX+Open+Source+-+FreePBX+Open+Source+-+Example+systemd+startup+script+for+FreePBX
system: freepbx
component: FreePBX Open Source - Version 13.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

As most distributions have moved to systemd, here's an example startup script that you may customize for your installation.

This has been tested to work on CentOS 7.

**Contents of /etc/systemd/system/freepbx.service**

wide1800

From there you can enable it so it starts automatically

Note that on Debian 8.1, you need to use **After=mysql.service**, not After=mariadb.service.

wide1800

And then start it yourself if you haven't already

wide1800

You can check the output of the startup with the 'systemctl status' command

wide1800---------------------------]   0%
Aug 17 09:20:07 firewall.xrobau.com fwconsole[5020]: 33/100 [=========>------------------]  33%
Aug 17 09:20:08 firewall.xrobau.com fwconsole[5020]: 66/100 [==================>---------]  66%
Aug 17 09:20:09 firewall.xrobau.com fwconsole[5020]: 99/100 [===========================>]  99%
Aug 17 09:20:09 firewall.xrobau.com fwconsole[5020]: 100/100 [============================] 100%
Aug 17 09:20:09 firewall.xrobau.com fwconsole[5020]: Asterisk Started on  5523
Aug 17 09:20:09 firewall.xrobau.com fwconsole[5020]: Running Post-Asterisk Scripts
Aug 17 09:20:09 firewall.xrobau.com systemd[1]: Started FreePBX VoIP Server.
[root@firewall ~]#]]>
