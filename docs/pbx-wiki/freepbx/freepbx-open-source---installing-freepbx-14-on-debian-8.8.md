---
title: FreePBX Open Source - Installing FreePBX 14 on Debian 8.8
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10289294/FreePBX+Open+Source+-+Installing+FreePBX+14+on+Debian+8.8
system: freepbx
component: FreePBX Open Source - Version 14.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

note1ee6bfcf-e54b-4652-8e84-1824f442f8f2

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

For Asterisk 16 you must enable app\_macro in make menuselect

### Initial System Setup

When installing the machine, at package selection make sure you pick - at least - 'web server' and 'SSH server'. You can also turn off 'Debian desktop environment'.

#### Log in as, or switch to, the Root User

Please  note: THIS IS IMPORTANT!  You must run the **entire** process as root. Attempting to use 'sudo' later on **will not work**. Please don't ignore this. You must run this entire installer as the root user. If will be helpful to enable ssh logins as root. To do so, you need to change the line 'PermitRootLogin without-password' to 'PermitRootLogin yes' in /etc/ssh/sshd\_config.  You can do this with the following commands.

wide1800

#### Update Your System

wide1800

#### Install Required Dependencies

wide1800

As part of this install, you will be asked several times for a mysql password. You can leave this blank (just push enter) as the instructions further down will generate a **secure** password. If you set a password now, you will cause problems further down. **Please do not set a mysql password unless you are confident in your abilities to secure a SQL server.**

#### Install nodejs

wide1800

#### Reboot server

wide1800

### Install Prerequisites

After you machine has rebooted, you are now sure you're running the latest Linux kernel. (At the time of writing this document, the Kernel supplied was 3.16.)

#### Install Legacy pear requirements

wide1800

### Install and Configure Asterisk

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI.

If you don't have any physical PSTN hardware attached to this machine, you don't need to install DAHDI.(For example, a T1 or E1 card, or a USB device). Most smaller setups will not have DAHDI hardware, and this step can be safely skipped.

wide1800wide1800

#### Compile and install Asterisk

wide1800

You will be prompted at the point to pick which modules to build. Most of them will already be enabled, but if you want to have MP3 support (eg, for Music on Hold), you need to manually turn on 'format\_mp3' on the first page.

After selecting 'Save & Exit' you can then continue

wide1800

#### Install and Configure FreePBX

#### Create the Asterisk user and set base file permissions.

wide1800

#### A few small modifications to Apache.

wide1800

#### Configure ODBC

Edit /etc/odbcinst.ini and add the following. Note that this command assumes you are installing to a new machine, and that the file is empty. If this is not a freshly installed machine, please manually verify the contents of the file, rather than just copying and pasting the lines below. The 'EOF' does no go in the file, it simply signals to the 'cat' command that you have finished pasting.

wide1800> /etc/odbcinst.ini << EOF
[MySQL]
Description = ODBC for MySQL
Driver = /usr/lib/x86\_64-linux-gnu/odbc/libmyodbc.so
Setup = /usr/lib/x86\_64-linux-gnu/odbc/libodbcmyS.so
FileUsage = 1
  
EOF]]>

You may need to verify these paths, if you're not on a x86\_64 machine. You can use the command `find / -name libmyodbc.so` to verify the location

Edit or create /etc/odbc.ini and add the following section. Note that, again, this command assumes you are installing to a new machine, and the file is empty. Please manually verify the contents of the files if this is not the case.

wide1800> /etc/odbc.ini << EOF
[MySQL-asteriskcdrdb]
Description=MySQL connection to 'asteriskcdrdb' database
driver=MySQL
server=localhost
database=asteriskcdrdb
Port=3306
Socket=/var/run/mysqld/mysqld.sock
option=3
  
EOF]]>

 Download and install FreePBX.

wide1800

**Restart Apache**

wide1800

### That's it!

You can now start using FreePBX.  Open up your web browser and connect to the IP address or hostname of your new FreePBX server.  You will see the Admin setup page, which is where you set your  'admin' account password, and configure an email address to receive update notifications.

There are (at the time of writing) approximately 50 additional modules that can be installed to enhance the usability of your FreePBX machine - you can install these via Module Admin.

We hope you enjoy using FreePBX 14!

## Automatic Startup

Please note you need to set up FreePBX to start asterisk (and it's associated services) on bootup. You can view an example systemd startup script here.
