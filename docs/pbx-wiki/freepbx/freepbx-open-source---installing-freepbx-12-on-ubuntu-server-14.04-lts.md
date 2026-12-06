---
title: FreePBX Open Source - Installing FreePBX 12 on Ubuntu Server 14.04 LTS
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10420302/FreePBX+Open+Source+-+Installing+FreePBX+12+on+Ubuntu+Server+14.04+LTS
system: freepbx
component: FreePBX Open Source - Version 12.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

### Initial System Setup

When installing the machine, at package selection make sure you pick - at least - OpenSSH Server, and 'LAMP Packages'.  This installs the base packages required.

#### Configure your root password.

wide1800

#### Switch to the Root User

Please  note: THIS IS IMPORTANT!  You must run the **entire** process as root. Attempting to use 'sudo' later on **will not work**. Please don't ignore this. You must run this command to switch to an interactive root shell.

wide1800

#### Update Your System

wide1800

#### Install Required Dependencies

wide1800

#### Reboot server

wide1800

#### Install Dependencies for Google Voice (if required)

You may skip this section if you do not require Google Voice support.

#### Install iksemel

wide1800

### Install and Configure Asterisk

#### Download Asterisk source files.

wide1800

#### Compile and install DAHDI.

If you don't have any physical hardware you don't need to run these commands

wide1800

#### Compile and install LIBPRI.

If you don't have any physical hardware you don't need to run these commands

wide1800

#### Compile and install pjproject

wide1800

#### Compile and Install jansson

wide1800

#### Compile and install Asterisk

wide1800

You will be prompted at the point to pick which modules to build. Most of them will be enabled, but if you want to have MP3 support, you need to manually turn on 'format\_mp3' on the first page.

After selecting 'Save & Exit' you can then continue

wide1800

#### Install Asterisk-Extra-Sounds

Note that this installs the (8khz) 'wav' soundfiles. If you're planning on running G722 (High Definition 'Wideband') audio, you **also** want to download the 722 codec pack, which is the second part. If you're not planning on using Wideband, you can skip that part.

wide1800

### Install and Configure FreePBX

#### Download and extract FreePBX.

wide1800

#### Now create the Asterisk user and set ownership permissions.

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

You may need to verify these paths, if you're not on a x86\_64 machine. You can use the command `find / -name [libmyodbc.so](http://libmyodbc.so/)` to verify the location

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

#### Prepare MySQL

You now need to generate a secure password for FreePBX to use to talk to MySQL.

wide1800/dev/null | base64 - | cut -c2-18`]]>

That will generate a quasi-random 16 character long password, which should be secure enough for most things.  If you had set the MySQL 'root' password to be something when you were installing the machine, you will need to add a -p*yourpassword* flag to the following lines

#### Configure Asterisk database in MYSQL.

wide1800

#### Set permissions on MYSQL database.

wide1800

#### Restart Asterisk and install FreePBX.

wide1800

#### Finally, one last mod and start FreePBX.

wide1800

### Start FreePBX

#### Navigate:

Now FreePBX is installed, it will be available via Apache. Open up your web browser and visit:

    http://**Address.Of.FreePBX.Server**/admin
