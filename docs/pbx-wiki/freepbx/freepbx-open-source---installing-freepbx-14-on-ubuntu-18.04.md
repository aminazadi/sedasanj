---
title: FreePBX Open Source - Installing FreePBX 14 on Ubuntu 18.04
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10616997/FreePBX+Open+Source+-+Installing+FreePBX+14+on+Ubuntu+18.04
system: freepbx
component: FreePBX Open Source - Version 14.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

note36a79256-2ee3-44b4-a2a5-bca0d0121ecb

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

Do not use the 18.04.1 '-live' ISO image as it has significant, and critical bugs. If you do so, you will need to run the 'Is my installation buggy' fix. Make sure you do **not** use a -live, image, and instead use an [ISO from the cdimages](http://cdimage.ubuntu.com/ubuntu/releases/18.04/release/) repository.

For Asterisk 16 you must enable app\_macro in make menuselect

# Initial System Setup

Nothing unusual is required when installing the machine, excepted to install **openssh-server** to accomplish the first step.

Note that this installation guide installs PHP 5.6. PHP 7 and higher is NOT SUPPORTED on FreePBX 14, and is provided on a best-effort basis. FreePBX Framework 14.0.3.15 and higher **may** install successfully with PHP 7, but it is not recommended.

## Log in as, or switch to, the Root User

**THIS IS IMPORTANT**!  You must run the **entire** process as root. Attempting to use 'sudo' later on **will not work**. Please don't ignore this.

wide1800

It will be helpful to enable ssh logins as root. To do so, you need to enable the 'PermitRootLogin' line in /etc/ssh/sshd\_config.  You can do this with the following commands:

wide1800

## Check if your installation is buggy

There is an issue with Ubuntu 18.04.1 installing incorrectly - See [this ticket](https://bugs.launchpad.net/subiquity/+bug/1783129?comments=all) for more information. Run the command '`grep backports /etc/apt/sources.list`' and if it **does not** return anything, you need to run the fix that we supplied in [comment 27](https://bugs.launchpad.net/subiquity/+bug/1783129/comments/27).  Note that this forces the use of the US mirrors. If you're not in the US (eg, if you're in Australia), you can change the URLs from 'us.archive' to 'au.archive', by doing something like `sed -i 's/us.archive/au.archive/' /etc/apt/sources.list` which will speed up your upgrades and installations dramatically.

## Update Your System

Now that you have ensured your machine is functioning correctly, you can proceed with the installation (and don't forget, you **must run all of this as root**). Start by installing the PHP 5.6 repository, and doing a complete update.

wide1800

## Install Dependencies

Note that this uses an older PHP 5.6. FreePBX 15 supports PHP 7.1 and higher.

wide1800

As part of this install, you may be asked (possibly several times) for a mysql password. **DO NOT SET A MYSQL PASSWORD AT THIS POINT.** Your machine will automatically generate a secure password later in the installation.

When prompted for Email configuration, make sure you set this correctly! Most machines will select 'Internet with smarthost', and use the SMTP server of your internet provider.

### Install nodejs

wide1800

### Fix permissions for the Asterisk user

wide1800

### Remove any 'sample' config files left over, and fix errors

These are a security vulnerability and **must** be removed before installing freepbx. There is also an incompatibility in the Ubuntu-supplied asterisk.conf which needs to be fixed.

wide1800

### Update Apache configuration

wide1800

### Fix 'Pear-GetOpt' compatibility issue.

The standard 'pear-getopt' uses 'each' which is Deprecated in PHP 7.  This simple patch fixes it

wide1800

### Install MySQL ODBC Connector

The MySQL ODBC connector is used for CDRs.

#### Download and install package

wide1800

#### Configure ODBC

Note that this assumes you haven't previously configured ODBC on this machine. If so, you will need to manually add the required data.

wide1800 /etc/odbc.ini << EOF
[MySQL-asteriskcdrdb]
Description=MySQL connection to 'asteriskcdrdb' database
driver=MySQL
server=localhost
database=asteriskcdrdb
Port=3306
Socket=/var/run/mysqld/mysqld.sock
option=3
Charset=utf8
EOF
cat > /etc/odbcinst.ini << EOF
[MySQL]
Description=ODBC for MySQL
Driver=/usr/lib/odbc/libmyodbc5w.so
Setup=/usr/lib/odbc/libodbcmy5S.so
FileUsage=1
EOF]]>

## Fix Ubuntu/Debian Paths

Debian and Ubuntu use /usr/share/asterisk for things like MOH and Sounds. As sounds are now controlled by FreePBX, you need to delete the system sounds, and link them to the correct location.

wide1800

# Download and Install FreePBX 14.

wide1800

If an error appears after install, then check php verison.

To downgrade it, launch this cmd line:

wide1800wide1800wide1800

# You've done it!

You can now start using FreePBX.  Open up your web browser and connect to the IP address or hostname of your new FreePBX server.  You will see the Admin setup page, which is where you set your 'admin' account password, and configure an email address to receive update notifications.

## Install additional modules

There are (at the time of writing) approximately 50 additional modules that can be installed to enhance the usability of your FreePBX machine - you can install these individually via Module Admin, or, you can simply run '`fwconsole ma installall`' to download and install all the additional modules available.

We hope you enjoy using FreePBX 14!

## Automatic Startup

Please note you need to set up FreePBX to start asterisk (and it's associated services) on bootup. You can view an example systemd startup script here.
