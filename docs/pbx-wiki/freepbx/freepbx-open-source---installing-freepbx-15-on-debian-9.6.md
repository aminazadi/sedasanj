---
title: FreePBX Open Source - Installing FreePBX 15 on Debian 9.6
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10289310/FreePBX+Open+Source+-+Installing+FreePBX+15+on+Debian+9.6
system: freepbx
component: FreePBX Open Source - Version 15.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

note11b7b3ae-1f6a-4fde-8ac3-28ec60434e04

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

**READ FIRST**

Manual installations of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Non-commercial modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

**\*\*\*\* COMMERCIAL MODULES CANNOT BE INSTALLED ON THIS OS \*\*\*\***

For Asterisk 16 you must enable app\_macro in make menuselect

### Initial System Setup

[Debian 9.6 iso.](https://cdimage.debian.org/cdimage/archive/9.6.0/amd64/iso-cd/)

When installing the machine, at package selection make sure you pick - at least - 'web server' and 'SSH server'. You can also turn off 'Debian desktop environment'.

#### Log in as, or switch to, the Root User

Please  note: THIS IS IMPORTANT!  You must run the **entire** process as root. Attempting to use 'sudo' later on **will not work**. Please don't ignore this. You must run this entire installer as the root user. If will be helpful to enable ssh logins as root. To do so, you need to change the line 'PermitRootLogin without-password' to 'PermitRootLogin yes' in /etc/ssh/sshd\_config.  You can do this with the following commands.

wide1800

#### Update Your System

wide1800

#### Install Required Dependencies

wide1800

#### Install nodejs

wide1800

#### Reboot server

wide1800

### Install Prerequisites

After you machine has rebooted, you are now sure you're running the latest Linux kernel. (At the time of writing this document, the Kernel supplied was 3.16.)

#### Install MariaDB ODBC

[mariadb-connector-odbc\_3.0.7-1\_amd64.deb](https://wiki-legacy.freepbx.org/download/attachments/122487323/mariadb-connector-odbc_3.0.7-1_amd64.deb?version=1&modificationDate=1546298952000&api=v2)

[mariadb-connector-client-library\_3.0.8-1\_amd64.deb](https://wiki-legacy.freepbx.org/download/attachments/122487323/mariadb-connector-client-library_3.0.8-1_amd64.deb?version=1&modificationDate=1546298942000&api=v2)

wide1800

*ODBC connector seems to be already present in mariadb-connector-client-library\_3.0.8-1\_amd64.deb*

#### Install Legacy pear requirements

wide1800

#### MariaDB Warning!

If the MariaDB server works in 'STRICT\_TRANS\_TABLES' mode you need to chage mode in **my.conf**

wide1800

to

wide1800

or

wide1800

Let's check mode login in mysql -u freepbxuser -p(the\_password) :

wide1800 SELECT @@SQL\_MODE, @@GLOBAL.SQL\_MODE;]]>

Thanks Astashov\_Alexey

### Install and Configure Asterisk

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI.

If you don't have any physical PSTN hardware attached to this machine, you don't need to install DAHDI.(For example, a T1 or E1 card, or a USB device). Most smaller setups will not have DAHDI hardware, and this step can be safely skipped.

wide1800wide1800

#### Compile and install Asterisk

Some scripts will have you enable CORE-SOUNDS and EXTRA-SOUNDS but this is unnecessary on FreePBX as the Sound Languages module will do this for you

wide1800

#### After selecting 'Save & Exit' you can then continue

wide1800

### Install and Configure FreePBX

#### Create the Asterisk user and set base file permissions.

wide1800

#### A few small modifications to Apache.

wide1800

#### Configure ODBC

Edit /etc/odbcinst.ini and add the following. Note that this command assumes you are installing to a new machine, and that the file is empty. If this is not a freshly installed machine, please manually verify the contents of the file, rather than just copying and pasting the lines below. The 'EOF' does no go in the file, it simply signals to the 'cat' command that you have finished pasting.

wide1800 /etc/odbcinst.ini
[MySQL]
Description = ODBC for MySQL (MariaDB)
Driver = /usr/local/lib/libmaodbc.so
FileUsage = 1
EOF]]>

You may need to verify these paths, if you're not on a x86\_64 machine. You can use the command `find / -name libmyodbc.so` to verify the location

Edit or create /etc/odbc.ini and add the following section. Note that, again, this command assumes you are installing to a new machine, and the file is empty. Please manually verify the contents of the files if this is not the case.

wide1800 /etc/odbc.ini
[MySQL-asteriskcdrdb]
Description = MySQL connection to 'asteriskcdrdb' database
Driver = MySQL
Server = localhost
Database = asteriskcdrdb
Port = 3306
Socket = /var/run/mysqld/mysqld.sock
Option = 3
EOF]]>

#### Download and install FreePBX.

wide1800

If you want to install Freepbx in another web root (e.g: *under /var/www/myroot*) , modify some Apache settings and restart it.

wide1800

#### Install all Freepbx modules

wide1800

#### That's it!

You can now start using FreePBX.  Open up your web browser and connect to the IP address or hostname of your new FreePBX server.  You will see the Admin setup page, which is where you set your  'admin' account password, and configure an email address to receive update notifications.

There are (at the time of writing) approximately 50 additional modules that can be installed to enhance the usability of your FreePBX machine - you can install these via Module Admin.

We hope you enjoy using FreePBX 15!

## Automatic Startup

Please note you need to set up FreePBX to start asterisk (and it's associated services) on bootup. You can view an example systemd startup script here.
