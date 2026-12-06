---
title: FreePBX Open Source - Installing FreePBX 12 on CentOS 6.5
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10551307/FreePBX+Open+Source+-+Installing+FreePBX+12+on+CentOS+6.5
system: freepbx
component: FreePBX Open Source - Version 12.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

### Initial System Setup

note2cefb477-5b6d-4225-b926-a2c33e08450a

You MUST run all of these commands as the root user!

You MUST run all of these commands as the root user!

note0c851f87-cf8c-480f-8dc4-c90a00c242e5

You **MUST** disable selinux.  selinux can cause strange behavior during the install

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

#### IPTables

Keeping IPTables turned off indefinitely is strongly discouraged. You will incur the wrath of high fees and hackers

You must disable the default iptables.  You can re-enable it later, once you have made the appropriate changes.  Information on iptables can be found with a quick Google search.  If iptables is left running, it will (at very least) block you from accessing the web interface.

See the current status:

wide1800

Disable iptables:

wide1800

Stop the service (this skips rebooting again):

wide1800

#### Auto Start MySQL

You must have mysql running for freepbx to operate normally.  You need to set it to start at boot time. with the following command:

wide1800

Then start mysqld if you don't plan on rebooting during the installation phase:

wide1800

#### Auto Start Apache

You will want Apache running, so you can access the FreePBX admin interface,  You need to set it to start at boot time. with the following command:

wide1800

Then start apache if you don't plan on rebooting during the installation phase:

wide1800

#### Install PearDB

wide1800

You may receive a warning:

At this time it is safe to ignore that message

#### Reboot server

wide1800

### Install Dependencies for Google Voice (If needed/wanted)

#### Install iksemel

wide1800

### Add the Asterisk User

wide1800

### Install and Configure Asterisk

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI and LibPRI

If you don't have any physical hardware you don't need to run these commands, however, it is still suggested to compile the modules, to allow you to add hardware later.

wide1800

### Compile and install pjproject

If you are doing this on a 64 bit system, please note that you MUST set the following during configure:

wide1800

### Compile and Install jansson

If you are doing this on a 64 bit system, please note that you MUST set the following during configure

wide1800

### Compile and install Asterisk

If you are doing this on a 64 bit system, please note that you MUST set the following during configure

wide1800

You will be prompted at the point to pick which modules to build. Most of them will be enabled, but if you want to have MP3 support, you need to manually turn on 'format\_mp3' on the first page.

After selecting 'Save & Exit' you can then continue

wide1800

### Install Asterisk-Extra-Sounds

Note that this installs the (8khz) 'wav' soundfiles and G722 (High Definition 'Wideband') audio.

wide1800

### Install and Configure FreePBX

#### Download and extract FreePBX.

wide1800

#### Set ownership permissions.

wide1800

#### A few small modifications to Apache.

wide1800

#### Configure Asterisk database in MYSQL.

wide1800

#### Set permissions on MYSQL database.

wide1800

#### Restart Asterisk and install FreePBX.

wide1800

If you see an error about "Uncaught exception 'RuntimeException' with message 'gpg took too long to run.'" it is safe to run "amportal a ma installall" again.

#### Finally, one last mod and start FreePBX.

wide1800

### Start FreePBX

#### Navigate:

<http://yourlocalipaddress/html> or if you prefer <http://localhost/admin>

### Install and Setup Commercial Modules

#### Enable the FreePBX Commercial yum repos

wide1800

#### yum clean all to clean out yum cache so it will find out new RPMs

wide1800

#### yum install needed RPMs for Commercial Modules

wide1800

#### Restart Apache and Install Sysadmin

wide1800

#### For Further information see: Installation on CentOS and RHEL based systems
