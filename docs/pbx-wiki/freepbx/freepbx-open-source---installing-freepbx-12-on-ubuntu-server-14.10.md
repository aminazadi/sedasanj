---
title: FreePBX Open Source - Installing FreePBX 12 on Ubuntu Server 14.10
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10616889/FreePBX+Open+Source+-+Installing+FreePBX+12+on+Ubuntu+Server+14.10
system: freepbx
component: FreePBX Open Source - Version 12.0 Installation
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

## Initial System Setup

When installing the machine, at package selection make sure you pick - at least - OpenSSH Server, and LAMP Server. You may install others, if wanted.

### Configure your root password.

wide1800

### Switch to the Root User

wide1800

### Update Your System

wide1800

### Install Required Dependencies

wide1800

### Reboot server

This is to ensure you're running the kernel version that you're going to be building your kernel modules against. You may skip this step if you're sure your running kernel is the latest.

wide1800

#### Install PearDB

wide1800

## Install and Configure Asterisk

### Download Asterisk source files.

wide1800

### Compile and install DAHDI and LibPRI

If you don't have any physical hardware you don't need to run these commands, however, it is still suggested to compile the modules, to allow you to add hardware later.

wide1800

### Compile and install pjproject

wide1800

### Compile and Install jansson

wide1800

### Compile and install Asterisk

wide1800

You will be prompted at the point to pick which modules to build. Most of them will be enabled, but if you want to have MP3 support, you need to manually turn on 'format\_mp3' on the first page.

After selecting 'Save & Exit' you can then continue

wide1800

### Install Asterisk-Extra-Sounds

Note that this installs the (8khz) 'wav' soundfiles and G722 (High Definition 'Wideband') audio.

wide1800

## Install and Configure FreePBX

### Download and extract FreePBX.

wide1800

### Now create the Asterisk user and set ownership permissions.

wide1800

### A few small modifications to Apache.

wide1800

### Prepare MySQL

You now need to generate a secure password for FreePBX to use to talk to MySQL.

wide1800/dev/null | base64 - | cut -c2-18`]]>

That will generate a quasi-random 16 character long password, which should be secure enough for most things.  If you had set the MySQL 'root' password to be something when you were installing the machine, you will need to add a -p*yourpassword* flag to the following lines

### Configure Asterisk database in MYSQL.

wide1800

### Set permissions on MYSQL database.

wide1800

### Restart Asterisk and install FreePBX.

wide1800

### Finally, one last mod and start FreePBX.

wide1800

### Start FreePBX

#### Navigate:

Now FreePBX is installed, it will be available via Apache. Open up your web browser and visit:

    http://**Address.Of.FreePBX.Server**/admin
