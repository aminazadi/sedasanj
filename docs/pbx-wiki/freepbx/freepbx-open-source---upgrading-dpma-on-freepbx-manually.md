---
title: FreePBX Open Source - Upgrading DPMA on FreePBX Manually
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/11829471/FreePBX+Open+Source+-+Upgrading+DPMA+on+FreePBX+Manually
system: freepbx
component: FreePBX Open Source - Sangoma D-Series
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

From the Asterisk CLI, you can confirm the current versions of Asterisk and DPMA as well as the DPMA license details

wide1800 core show version
Asterisk 13.29.2 built by mockbuild @ jenkins2.schmoozecom.net on a x86\_64 running Linux on 2019-12-17 03:57:42 UTC
 
 
> digium\_phones show version
Digium Phone Module for Asterisk Version 13.0\_3.4.3
 
 
> digium\_phones license status
OK, Valid product license found]]>

You also need to know if the OS is 32 or 64 bit. You can get that from the bash prompt with the command:

wide1800

For the above example, we have Asterisk 13, DPMA version 3.4.3 on a 64 bit OS. We want to upgrade DPMA to current.

Browse to the DPMA download page: <https://my.digium.com/en/docs/DPMA/dpma-download/>

And get the URL to download the latest version of DPMA. Use wget to download the tarball to the PBX to a temporary location

wide1800] 1,038,751   2.78M/s   in 0.4s
 
2021-04-13 19:41:46 (2.78 MB/s) - â€œres\_digium\_phone-13.0\_3.6.3-x86\_64.tar.gzâ€]]>

Decompress the tarball

wide1800

Locate the Asterisk modules folder on your system

wide1800

Make backups of the existing DPMA files

[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]# mv /usr/lib64/asterisk/modules/[res\_digium\_phone.so](http://res_digium_phone.so/) /usr/lib64/asterisk/modules/[res\_digium\_phone.so](http://res_digium_phone.so/).back  
[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]# mv /usr/lib64/asterisk/modules/[res\_pjsip\_dialog\_info\_digium\_body\_supplement.so](http://res_pjsip_dialog_info_digium_body_supplement.so/) /usr/lib64/asterisk/modules/[res\_pjsip\_dialog\_info\_digium\_body\_supplement.so](http://res_pjsip_dialog_info_digium_body_supplement.so/).back  
mv: cannot stat `/usr/lib64/asterisk/modules/[res\_pjsip\_dialog\_info\_digium\_body\_supplement.so](http://res_pjsip_dialog_info_digium_body_supplement.so/)': No such file or directory  
[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]# mv /usr/lib64/asterisk/modules/[res\_pjsip\_endpoint\_identifier\_dpma.so](http://res_pjsip_endpoint_identifier_dpma.so/) /usr/lib64/asterisk/modules/[res\_pjsip\_endpoint\_identifier\_dpma.so](http://res_pjsip_endpoint_identifier_dpma.so/).back  
[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]#  
[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]#  
[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]# cp [res\_digium\_phone.so](http://res_digium_phone.so/) /usr/lib64/asterisk/modules/  
[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]# cp [res\_pjsip\_endpoint\_identifier\_dpma.so](http://res_pjsip_endpoint_identifier_dpma.so/) /usr/lib64/asterisk/modules/  
[root@63251293 res\_digium\_phone-13.0\_3.6.3-x86\_64]# fwconsole chown
