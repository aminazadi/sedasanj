---
title: FreePBX Open Source - How to Install FreePBX 17 on Debian 12 with Asterisk
  21
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10682545/FreePBX+Open+Source+-+How+to+Install+FreePBX+17+on+Debian+12+with+Asterisk+21
system: freepbx
component: FreePBX Open Source - Version 17.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

**READ FIRST**

Manual installation of FreePBX is considered an EXPERTS ONLY exercise. This method of installation is enough to get CORE functionality of FreePBX. Some modules may not function as expected or detailed in the Wiki's. Certain modules and features may require additional software to be installed and configured on the server.

This manual-install method builds a FreePBX system with the following specifications:

- FreePBX 17
- Asterisk  21
- PHP 8.2
- Maria DB (v10.11)
- Node JS (v18.16)
- 64-bit Intel/AMD (x86\_64) platform

## Step-by-step guide

All commands are to be run as the root user, either by directly logging in as root or by using `sudo su -` .

Start from a base Debian 12 installation. All necessary packages will be installed through the following commands.

#### Prerequisite recommended OS update

Update the OS to current and install the required packages

wide1800

#### PHP 8.2 Installation

If the host Debian OS do not have PHP 8.2 then installed below required packages.

FreePBX 17 supports PHP 8.2 only so if you are running older PHP version or newer PHP version then please remove that version and install the PHP 8.2 version.

Removing PHP version - "*apt-get purge phpX.\**"  where X is the PHP version for example 7 for PHP v7.2 or 8 for PHP 8.1

wide1800

#### Asterisk Installation

Download asterisk source and compilation

wide1800

Create asterisk user and give permission

wide1800> /etc/ld.so.conf.d/x86\_64-linux-gnu.conf
ldconfig]]>

#### Configure Apache web server

wide1800

#### Configure ODBC

wide1800 /etc/odbcinst.ini
[MySQL]
Description = ODBC for MySQL (MariaDB)
Driver = /usr/lib/x86\_64-linux-gnu/odbc/libmaodbc.so
FileUsage = 1
EOF]]>wide1800 /etc/odbc.ini
[MySQL-asteriskcdrdb]
Description = MySQL connection to 'asteriskcdrdb' database
Driver = MySQL
Server = localhost
Database = asteriskcdrdb
Port = 3306
Socket = /var/run/mysqld/mysqld.sock
Option = 3
EOF]]>

#### Install FreePBX

wide1800

#### Get the rest of the modules

Only a very basic system is installed at this point. You will probably want to install all the modules. Alternatively, you can skip this and pick-and-choose the individual modules you want later.

wide1800

#### Set up systemd (startup script)

wide1800 /etc/systemd/system/freepbx.service
[Unit]
Description=FreePBX VoIP Server
After=mariadb.service
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/fwconsole start -q
ExecStop=/usr/sbin/fwconsole stop -q
[Install]
WantedBy=multi-user.target
EOF]]>wide1800

## Troubleshooting Tips

1. If the Network/subnet is different then you need to run the below command to get the GUI access.

# ufw allow proto tcp from any to any port 80,443
