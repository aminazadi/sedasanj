---
title: FreePBX Open Source - Installing FreePBX 2.11 on Debian Wheezy
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/9830444/FreePBX+Open+Source+-+Installing+FreePBX+2.11+on+Debian+Wheezy
system: freepbx
component: FreePBX Open Source - Version 2.11 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

### Initial System Setup

#### Install sudo

wide1800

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

wide1800

At this time it is safe to ignore that message

#### Reboot server

wide1800

### Install Dependencies for Google Voice

#### Install iksemel

wide1800

### Install and Configure Asterisk

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI.

wide1800

#### Compile and install LIBPRI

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

Then on the FreePBX webUI got to the ‘Module Admin’ and uninstall and reinstall the ‘Camp On’ module. This should resolve the Symlink issue.
