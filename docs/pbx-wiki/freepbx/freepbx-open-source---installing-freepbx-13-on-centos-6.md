---
title: FreePBX Open Source - Installing FreePBX 13 on CentOS 6
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10420359/FreePBX+Open+Source+-+Installing+FreePBX+13+on+CentOS+6
system: freepbx
component: FreePBX Open Source - Version 13.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

note9ac10c29-0e2d-46bc-9318-eaa4f2ec9e4b

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

\*\*\*\* COMMERCIAL MODULES NOT SUPPORTED See How to Purchase FreePBX Commercial Modules\*\*\*\*

## Install CentOS 6

### Initial System Setup

You MUST run all of these commands as the root user!

You **MUST** disable selinux.  selinux can cause strange behavior during the install

#### Disable selinux

In /etc/sysconfig/selinux , change the following lines:

wide1800

reboot, and verify the selinux status by running 'sestatus'. It should say:

wide1800

SELinux did not disable!

Generally /etc/sysconfig/selinux is linked to /etc/selinux/config but in some cases they are separate files. If the above steps do not disable selinux you will need to perform one extra step:  
`sed -i 's/\(^SELINUX=\).*/\SELINUX=disabled/' /etc/selinux/config`

#### Update Your System

wide1800

#### Install Additional Required Dependencies

wide1800

#### IPTables

:warning:atlassian-warning#FFBDAD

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

WARNING: "pear/DB" is deprecated in favor of "pear/MDB2"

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

If you are doing this on a 32 bit system, please note that you MUST set the following during configure:  
--libdir=/usr/lib

wide1800

### Compile and Install jansson

If you are doing this on a 32 bit system, please note that you MUST set the following during configure: --libdir=/usr/lib

wide1800

### Compile and install SpanDSP

If you are doing this on a 32 bit system, please note that you MUST set the following during configure: --libdir=/usr/lib

**SpanDSP**

wide1800

### Compile and install Asterisk

If you are doing this on a 32 bit system, please note that you MUST set the following during configure: --libdir=/usr/lib

wide1800

You will be prompted at the point to pick which modules to build. Most of them will be enabled, but if you want to have MP3 support, you need to manually turn on 'format\_mp3' on the first page.

After selecting 'Save & Exit' you can then continue

wide1800

### Install Asterisk-Extra-Sounds

Note that this installs the (8khz) 'wav' soundfiles and G722 (High Definition 'Wideband') audio.

wide1800

#### Set ownership permissions

If you are doing this on a 32 bit system, please note that you MUST set the following during configure: chown -R asterisk. /usr/lib/asterisk

wide1800

#### A few small modifications to Apache.

wide1800

### Install and Configure FreePBX

#### Download and extract FreePBX.

wide1800

### That's it!

You can now start using FreePBX.  Open up your web browser and connect to the IP address or hostname of your new FreePBX server.  You will see the Admin setup page, which is where you set your  'admin' account password, and configure an email address to receive update notifications.

We hope you enjoy using FreePBX 13!

#### Install and Setup Commercial Modules

[Optional] Additional Installation Steps

If you wish to use Commercial Modules you will need to perform the additional steps below.

**Enable the FreePBX Commercial yum repos**

wide1800

#### yum clean all to clean out yum cache so it will find out new RPMs

wide1800

#### yum install needed RPMs for Commercial Modules

wide1800

**Ensure you have the right mirrors to download and obtain commercial modules**

wide1800

#### Restart Apache and Install Sysadmin

wide1800

#### For Further information see: Installation on CentOS 6.X and RHEL 6.X based systems
