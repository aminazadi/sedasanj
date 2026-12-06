---
title: FreePBX Open Source - Installing FreePBX 13 on CentOS 7
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584183/FreePBX+Open+Source+-+Installing+FreePBX+13+on+CentOS+7
system: freepbx
component: FreePBX Open Source - Version 13.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

noteb4316f68-805a-4b32-8617-a35225f4d00d

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

## Install Centos 7

### Initial System Setup

You MUST run all of these commands as the root user!

You **MUST** disable selinux.  selinux can cause strange behavior during the install

#### Disable selinux

In /etc/sysconfig/selinux , change the following lines:

wide1800

reboot, and verify the selinux status by running 'sestatus'. It should say:

wide1800

#### Update Your System

wide1800

#### Install Additional Required Dependencies

wide1800

#### **Install Legacy Pear requirements**

wide1800

#### Firewalld Basic Configuration

You must open port 80 so that you can access the administration interface

wide1800

#### Enable and Start MariaDB

You must have MariaDB running for freepbx to operate normally.  It must start automatically, and be running continuously.

wide1800

Now that our MariaDB database is running, we want to run a simple security script that will remove some dangerous defaults and lock down access to our database system a little bit

wide1800

The prompt will ask you for your current root password. Since you just installed MySQL, you most likely won’t have one, so leave it blank by pressing enter. Then the prompt will ask you if you want to set a root password. **Do not set a root password.** We secure the database automatically, as part of the install script.  Apart from that you can chose yes for the rest. This will remove some sample users and databases, disable remote root logins, and load these new rules so that MySQL immediately respects the changes we have made.

#### Enable and Start Apache

FreePBX uses the Apache web server, so this must be started and running.

wide1800

### Install Dependencies for Google Voice (if required)

#### Install iksemel

wide1800

### Add the Asterisk User

wide1800

### Install and Configure Asterisk

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI

If you don't have any physical PSTN hardware attached to this machine, you don't need to install DAHDI (For example, a T1 or E1 card, or a USB device). Most smaller setups will not have DAHDI hardware, and this step can be safely skipped.

wide1800

### Compile and install pjproject

wide1800

### Compile and Install jansson

wide1800

### Compile and install Asterisk

BUG:

Some versions of Asterisk will crash with a missing ari.conf <https://issues.asterisk.org/jira/browse/ASTERISK-27026>

You may wish to "mkdir -p /etc/asterisk && touch /etc/asterisk/ari.conf" after compiling Asterisk

wide1800

You will be prompted at the point to pick which modules to build. Most of them will already be enabled, but if you want to have MP3 support (eg, for Music on Hold), you need to manually turn on 'format\_mp3' on the first page.

After selecting 'Save & Exit' you can then continue

wide1800

### Install Asterisk Soundfiles.

The 'make install' above installs a standard low-quality base sound file by default. This is suitable if you are on a small, underpowered system (such as a Rasberry Pi), but on a larger system you should install higher quality soundfiles. Note that this installs the (8khz) 'wav' soundfiles and G722 (High Definition 'Wideband') audio.

wide1800

#### Set Asterisk ownership permissions.

wide1800

### Install and Configure FreePBX

#### A few small modifications to Apache.

wide1800

#### Download and install FreePBX.

wide1800

### That's it!

You can now start using FreePBX.  Open up your web browser and connect to the IP address or hostname of your new FreePBX server.  You will see the Admin setup page, which is where you set your  'admin' account password, and configure an email address to receive update notifications.

We hope you enjoy using FreePBX 13!

### Automatic Startup

Please note you need to set up FreePBX to start asterisk (and it's associated services) on bootup. You can view an example systemd startup script here.
