---
title: FreePBX Open Source - Installing FreePBX 16 on Debian 10.9
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10289322/FreePBX+Open+Source+-+Installing+FreePBX+16+on+Debian+10.9
system: freepbx
component: FreePBX Open Source - Version 16.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttruenote776efe0c-0439-490a-a213-90611f930340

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

|  |
| --- |
|  |

#### Update Your System

|  |
| --- |
|  |

#### Install the SURY Repository Signing Key

|  |
| --- |
|  |

#### Install the SURY Repository and Update  your system packages

|  |
| --- |
|  |

#### Install Required Dependencies

|  |
| --- |
|  |

#### Install nodejs

|  |
| --- |
|  |

#### Reboot server

|  |
| --- |
|  |

### Install Prerequisites

After you machine has rebooted, you are now sure you're running the latest Linux kernel. (At the time of writing this document, the Kernel supplied was 4.19.0-16.)

#### Install MariaDB ODBC

[libssl1.0.2\_1.0.2u-1\_deb9u4\_amd64.deb](https://wiki-legacy.freepbx.org/download/attachments/202375584/libssl1.0.2_1.0.2u-1_deb9u4_amd64.deb?version=1&modificationDate=1619686336000&api=v2) - This is the dependency for mariadb-connector-odbc.

[mariadb-connector-odbc\_3.0.7-1\_amd64.deb](https://wiki-legacy.freepbx.org/download/attachments/202375584/mariadb-connector-odbc_3.0.7-1_amd64.deb?version=1&modificationDate=1619525406000&api=v2)

|  |
| --- |
|  |

#### MariaDB Warning!

If the MariaDB server works in 'STRICT\_TRANS\_TABLES' mode you need to change mode in **/etc/mysql/my.conf**

|  |
| --- |
|  |

to

|  |
| --- |
|  |

or

|  |
| --- |
|  |

Let's check mode login in mysql :

|  |
| --- |
| SELECT @@SQL\_MODE, @@GLOBAL.SQL\_MODE;]]> |

### Install and Configure Asterisk

#### Install Kernel Source for Asterisk

|  |
| --- |
|  |

#### Download Asterisk source files.

|  |
| --- |
|  |

#### Compile and install DAHDI.

If you don't have any physical PSTN hardware attached to this machine, you don't need to install DAHDI.(For example, a T1 or E1 card, or a USB device). Most smaller setups will not have DAHDI hardware, and this step can be safely skipped.

|  |
| --- |
|  |

|  |
| --- |
|  |

#### Compile and install Asterisk

Some scripts will have you enable CORE-SOUNDS and EXTRA-SOUNDS but this is unnecessary on FreePBX as the Sound Languages module will do this for you

|  |
| --- |
|  |

#### After selecting 'Save & Exit' you can then continue

|  |
| --- |
|  |

### Install and Configure FreePBX

#### Create the Asterisk user and set base file permissions.

|  |
| --- |
|  |

#### A few small modifications to Apache.

|  |
| --- |
|  |

#### Configure ODBC

Edit /etc/odbcinst.ini and add the following. Note that this command assumes you are installing to a new machine, and that the file is empty. If this is not a freshly installed machine, please manually verify the contents of the file, rather than just copying and pasting the lines below. The 'EOF' does no go in the file, it simply signals to the 'cat' command that you have finished pasting.

|  |
| --- |
| /etc/odbcinst.ini [MySQL] Description = ODBC for MySQL (MariaDB) Driver = /usr/local/lib/libmaodbc.so FileUsage = 1 EOF]]> |

You may need to verify these paths, if you're not on a x86\_64 machine. You can use the command `find / -name libmyodbc.so` to verify the location

Edit or create /etc/odbc.ini and add the following section. Note that, again, this command assumes you are installing to a new machine, and the file is empty. Please manually verify the contents of the files if this is not the case.

|  |
| --- |
| /etc/odbc.ini [MySQL-asteriskcdrdb] Description = MySQL connection to 'asteriskcdrdb' database Driver = MySQL Server = localhost Database = asteriskcdrdb Port = 3306 Socket = /var/run/mysqld/mysqld.sock Option = 3 EOF]]> |

#### Download and install FreePBX.

|  |
| --- |
|  |

If you want to install Freepbx in another web root (e.g: *under /var/www/myroot*) , modify some Apache settings and restart it.

|  |
| --- |
|  |

#### Install all Freepbx modules

|  |
| --- |
|  |

#### That's it!

You can now start using FreePBX.  Open up your web browser and connect to the IP address or hostname of your new FreePBX server.  You will see the Admin setup page, which is where you set your  'admin' account password, and configure an email address to receive update notifications.

There are (at the time of writing) approximately 50 additional modules that can be installed to enhance the usability of your FreePBX machine - you can install these via Module Admin.

We hope you enjoy using FreePBX 16!

## Automatic Startup

Please note you need to set up FreePBX to start asterisk (and it's associated services) on bootup. You can view an example systemd startup script here.
