---
title: FreePBX Open Source - How to Install GRUB Boot Loader
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/481296436/FreePBX+Open+Source+-+How+to+Install+GRUB+Boot+Loader
system: freepbx
component: FreePBX Open Source - FreePBX 17
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

This article describes necessary steps for installing and configuring the GRUB boot loader to a software-based RAID1 array.

This RAID1 setup and bootloader configuration process is automated if you instead use the FreePBX v17 ISO.

**Description:** *Configure and install the GRUB boot loader to a Software-based RAID array. This guide assumes you have chosen the simplest RAID1 setup.*

## Install the GRUB boot loader

**NOTE:**

*The Debian OS installer by default only installs the GRUB boot loader to the main hard disk in the software-based RAID array. It is best to install the boot loader to all disks in the RAID1 array in the event that (1) a drive failure occurs and you need to boot from the secondary drive or (2) due to swapping hard drive connections physically in the chassis, the other drive becomes the primary drive.*

1. Access the server console via a direct keyboard/mouse/monitor connection to the server, SSH, or via Debian Control Panel.
2. Log in with the root user, or another administrative user on the system. This is the password set in the "**Set Up Users and Passwords**" section of the "**Step By Step Debian 12 Installation**" guide.
3. Initiate the process of installing the GRUB boot loader. Depending on the configuration of your server BIOS, you will need to execute following commands:

   After entering in the above command at the terminal, press “Enter“ key
4. From the "**Configuring grub-pc**", leave the "**linux command line:**" text field **blank**, then press the "**Enter**" key.
5. From the "**Configuring grub-pc**" screen, type the word "**quiet**" into the "**linux default command line:**" text field, then press the "**Enter**" key.
6. From the "**Configuring grub-pc**" (or the "**configuring grub-efi-amd64**" if UEFI) screen, [***select every physical drive you added to the RAID1 array***](https://help.ggcircuit.com/knowledge/appendix-ii-debian-os-installation-to-a-software-raid-array) when installing the OS to the RAID array, then press the "**Enter**" key.
7. Reboot the debian server with the following command:
