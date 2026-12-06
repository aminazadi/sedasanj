---
title: FreePBX Open Source - Installing FreePBX 2.11 on Centos 6.3
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/9797684/FreePBX+Open+Source+-+Installing+FreePBX+2.11+on+Centos+6.3
system: freepbx
component: FreePBX Open Source - Version 2.11 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falselistfalse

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

#### Install Required Dependencies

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

wide1800

At this time it is safe to ignore that message

#### Reboot server

wide1800

### Install Dependencies for Google Voice

#### Install iksemel

wide1800

### Install and Configure Asteriskfreepbx-2.11.0.43.tgz

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI.

If you have no TDM cards you can skip this step

If you encounter this message: *You do not appear to have the sources for the 2.6.32-358.23.2.el6.x86\_64 kernel installed.*  
Run this command:

wide1800

If that doesn't fix the problem, you may have removed the directory /usr/src/kernels . It's easy to fix. Just run these two commands:

wide1800

You can now repeat the installation steps below.

wide1800

#### Compile and install LIBPRI.

If you have no TDM cards you can skip this step

wide1800

#### Compile and install Asterisk

During the make menuselect, please choose all options you wish to compile into Asterisk.    
For example, if you want to enable srtp, be sure to enable it at:

wide1800 res\_srtp]]>wide1800

#### Install Asterisk-Extra-Sounds

wide1800

### Install and Configure FreePBX

#### Download and extract FreePBX.

wide1800

#### Now create the Asterisk user and set ownership permissions.

wide1800

#### A few small modifications to Apache.

wide1800

#### Configure Asterisk database in MYSQL.

wide1800

#### Set permissions on MYSQL database.

wide1800

#### Restart Asterisk and install FreePBX.

wide1800

\*\* If “. /install\_amp” fails to run correctly, in terminal type:

wide1800

#### Finally, one last mod and start FreePBX.

wide1800

### Start FreePBX

#### Navigate:

<http://yourlocalipaddress/html> or if you prefer <http://localhost/admin>

After you enable and update the modules in FreePBX You might see the following error.  
***Symlink from modules failed***

To correct this error do the following:

Delete the list of failed files

wide1800

Then on the FreePBX webUI go to the ‘Module Admin’ and uninstall and reinstall the ‘Camp On’ module. This should resolve the Symlink issue.
