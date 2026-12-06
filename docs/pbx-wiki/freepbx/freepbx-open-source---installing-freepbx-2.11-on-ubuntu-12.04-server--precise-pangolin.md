---
title: FreePBX Open Source - Installing FreePBX 2.11 on Ubuntu 12.04 Server (Precise
  Pangolin)
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/101613595/FreePBX+Open+Source+-+Installing+FreePBX+2.11+on+Ubuntu+12.04+Server+Precise+Pangolin
system: freepbx
component: FreePBX Open Source - Version 2.11 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

23falsedefaultlistfalse

## **Install Ubuntu 12.04 Server LTS 32 or 64-bit**

**Commercial Modules**

Commercial modules and add-ons are not currently supported on the Ubuntu platform. Commercial Modules can be purchased in the [FreePBX Distro Market Place](http://schmoozecom.com/oss-signup.php) and are only supported on the FreePBX Distro platform.

### Initial System Setup

#### Configure your root password.

wide1800

#### Switch to the Root User

wide1800

#### Update Your System

wide1800

#### Install Required Dependencies

wide1800

#### Install PearDB

wide1800

You may receive a warning:

WARNING: "pear/DB" is deprecated in favor of "pear/MDB2"

At this time it is safe to ignore that message

#### Reboot server

wide1800

### **Install Dependencies for Google Voice**

#### Install iksemel

wide1800

### **Install and Configure Asterisk**

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI.

wide1800

#### Compile and install LIBPRI.

wide1800

#### Compile and install Asterisk

wide1800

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

./install\_amp --username=asteriskuser --password=$ASTERISK\_DB\_PW --webroot /var/www

#### Finally, one last mod and start FreePBX.

wide1800

### **Start FreePBX**

#### Navigate:

<http://yourlocalipaddress/html> or if you prefer <http://localhost/admin>

After you enable and update the modules in FreePBX You might see the following error.  
**Symlink from modules failed**

To correct this error do the following:

- Delete the list of failed files

cd /etc/asterisk

rm ccss.conf confbridge.conf features.conf sip.conf iax.conf logger.conf extensions.conf sip\_notify.conf

- Then on the FreePBX webUI go to the ‘Module Admin’ and uninstall and reinstall the ‘Camp On’ module. This should resolve the Symlink issue.
