---
title: FreePBX Open Source - Step By Step Debian 12 Installation
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/295403538/FreePBX+Open+Source+-+Step+By+Step+Debian+12+Installation
system: freepbx
component: FreePBX Open Source - FreePBX 17
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

The FreePBX v17 ISO makes this much easier by *preseeding* reasonable defaults automatically. Once the Rufus step is complete with the v17 ISO burned to your USB stick, then the rest of the steps outlined on this page are (mostly) no longer necessary.

## Introduction

Below is the step by step guide to make the Debian 12 USB drive and install Debian 12 on the server. Once Debian 12 is installed then FreePBX 17 can be installed using the steps up at FreePBX Open Source - FreePBX 17 Installation

## Making the Debian 12 Bootable USB

1. Download the latest netinstall version of Debian 12 up at <https://www.debian.org/releases/bookworm/debian-installer/> .
2. Download Rufus from <https://rufus.ie/en/> to make the bootable USB drive from the Debian 12 ISO. Use the options as shown below. This will delete everything on the USB drive

## Installation Debian 12 from USB

1. Boot from Debian USB drive. Once the installer boots select the Graphic Install option.
2. Next, select your Language from the list.
3. Next, select your country from the list.
4. Next, select your keyboard layout from the list
5. Enter a hostname for your system. In this example we will use FreePBX17.
6. Enter a root password for the system (optional). *Or, don’t enter one, if you want to use ‘sudo’ with the default/primary user account that you will setup in the next step.* Our support team typically uses root logins to provide advanced support services, but we are moving towards non-root logins in accordance with changing industry security standards.
7. Enter the full name for the user account. This is required on Debian 12
8. Enter the username for the user account you would like to setup. This is required for Debian 12.
9. Enter the password for the user account.
10. Select the server's timezone. This is based on the country selection done previously.
11. Select the “Guided- use entire disk” option in most cases. An LVM can be used as well if you would like a more advanced setup.

    1. To configure software RAID, follow the steps at FreePBX Open Source - Debian OS Installation with Software RAID
12. Select the disk to install Debian 12 onto.
13. Select the “All files in one partition” option unless of course you would like a more advanced setup.
14. Select the “Finish partitioning and write changes to disk” option and continue.
15. Select “yes” to confirm you want to write changes to the disk.
16. Select “no” to scanning more media.
17. Select a Country close to where the server is installed. If you are using the netinstall version of Debian 12 packages will be downloaded during the installation.
18. Select the mirror you prefer in the country you’ve selected.
19. Enter a HTTP proxy if one is required in your network. Leave this blank in most cases.
20. Select YES or NO depending on if you want to report system stats back to Debian developers.
21. Only leave **“SSH Server”** and **“Standard System Utilities”** selected. If you would like a Desktop you can install these options, but in most cases the PBX will be managed via the webUI and SSH. There is no need to have a Desktop installed on the PBX.
22. Select YES to install the GRUB boot loader.
23. Select your hard drive. This is where GRUB will be installed.
24. Installation complete. Remove the USB key and press continue to reboot.
25. Once the system boots up, login as root.
26. Once logged in, run the commands below. This has to be done to enable ROOT ssh access (your choice - but should you need support, our support team often requests this as it has been customary procedure for many years.)  
    **Commands:**

    > /etc/ssh/sshd\_config
    service ssh restart
    ip addr]]>

Its recommended to configure the "su -" command or the "sudo" package for your newly created user then enabling root user ssh directly.

This step is mainly for advanced user.

27. Once you get the systems IP from “ip addr” SSH into the Debian system as root.
28. Once you are logged in via SSH you can run the command below to install packages that typically were preinstalled on FreePBX 16 and lower. These are OPTIONAL packages.
29. At this point proceed to FreePBX Open Source - FreePBX 17 Installation to start the FreePBX17 Installation.
