---
title: FreePBX Open Source - Update system software on FreePBX 17
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/2121924609/FreePBX+Open+Source+-+Update+system+software+on+FreePBX+17
system: freepbx
component: FreePBX Open Source - FreePBX 17
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## Audience

Systems Administrators, DevOps Teams, Security Personnel, PBX Operators.

The following steps should be executed periodically on your FreePBX 17 system running on Debian 12 GNU/Linux. Following these steps will ensure that you get the latest upstream system packages from the Debian operating system maintainers, as well as Sangoma’s packages, including important security updates.

panel\_c1

These steps are for users who want to stay on FreePBX 17. *These steps are different than previous FreePBX versions.*

panel\_c1

These steps will NOT upgrade your FreePBX modules. Please use the PBX GUI **Admin → Module Admin → Module Updates** page or `fwconsole ma` CLI tools for that. *This part is nearly identical to recent previous FreePBX versions.*

## Prerequisites

You must already have FreePBX 17 installed on Debian 12 with a reasonable set of package repositories defined in the system’s `/etc/apt/sources.list` file and/or separate files in the `/etc/apt/sources.list.d/` directory. (Note that the lines beginning with `#` are comments.)

For example, from a recent FreePBX 17 ISO installation:

wide4000truenoteeca9a1be247cpanel\_c1

The above may look slightly different if you are on a cloud provider, or installed Debian manually then ran the FreePBX 17 shell installer on your own, chose Debian mirrors closer to where you live, modified the contents, etc.

The above may look slightly different if you are on a cloud provider, or installed Debian manually then ran the FreePBX 17 shell installer on your own, chose Debian mirrors closer to where you live, modified the contents, etc.

panel\_c1

It is **very important** to explicitly include the Debian security repositories (see lines 7 and 8 above).

## Procedure

1. Log in via SSH using your system-level username (typically *sangoma*) and password. This is the account that you setup when you installed the Debian 12 operating system. This is NOT the same as the PBX GUI web Administrator Control Panel (ACP) account.

2. Type `sudo apt update` and press Enter. You may need to enter your password again. You may see some information about out-of-date keys, especially if you have not updated in a long time. Double-check these online via web search as necessary per your risk level.

3. Type `sudo apt upgrade` and press Enter. Please make ***very sure*** that you are staying on Debian 12 bookworm oldstable **AND DO NOT PROCEED IF ANYTHING SAYS DEBIAN 13, TRIXIE, STABLE or similar**. This check is gated: you need to confirm the upgrade.
4. Type `sudo systemctl restart apache2` and press Enter.
5. WARNING: This last step will drop most calls! Type `sudo fwconsole restart` and press Enter. If this fails, then you may need to run `sudo fwconsole chown` and/or reboot the system. *A complete reboot is the surest way to confirm all parts of your system applied the updates e.g. the Linux kernel will not change until you reboot.*

panel\_c1

DO NOT proceed with the upgrade (step 3) if anything on your screen says Debian 13, trixie, or stable. See further discussion on our FreePBX community forums for guidance: <https://community.freepbx.org/t/special-note-for-updating-freepbx-17-installations-following-the-release-of-debian-13-trixie/106954>

## Summary

wide4000true
