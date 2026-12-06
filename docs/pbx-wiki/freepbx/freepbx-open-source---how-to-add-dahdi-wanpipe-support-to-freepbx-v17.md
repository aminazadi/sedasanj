---
title: FreePBX Open Source - How to Add DAHDI/Wanpipe support to FreePBX V17
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/697860097/FreePBX+Open+Source+-+How+to+Add+DAHDI+Wanpipe+support+to+FreePBX+V17
system: freepbx
component: FreePBX Open Source - FreePBX 17
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

Using the FreePBX 17 ISO with the PUB, UPG or INT spice levels will install the Debian OS and run the shell script for you *to effectively perform almost all of the steps outlined on this page **automatically*** (except for the [DAHDI card configuration linked from the last step](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/697860097/FreePBX+Open+Source+-+How+to+Add+DAHDI+Wanpipe+support+to+FreePBX+V17#DAHDI-CARD-Configuration).)

# Overview

This guide explains how to add DAHDI/Wanpipe support to FreePBX 17 running on Debian 12. It covers both fresh installations and adding DAHDI support to an existing FreePBX 17 setup.

# Installing DAHDI Support on FreePBX 17

By default, the installation script does not install the DAHDI/WANPIPE drivers, so you need to use the **dahdi** option to install the DAHDI/WANPIPE drivers.

### Fresh Installation with DAHDI Support

To install FreePBX 17 with DAHDI support, run the following command:

wide1800

### Adding DAHDI Support to an Existing FreePBX 17 Installation

If you are adding DAHDI support to an already running FreePBX 17 installation, use:

wide1800

# Downgrading the Kernel Version

If you are planning to install FreePBX 17 with DAHDI support or are already running FreePBX 17 on Debian 12 and plan to use DAHDI, you must ensure that your system is using a DAHDI-supported kernel version. The latest supported version at this time is **6.1.0-32**. If your system has a newer kernel (e.g., **6.1.0-33**), you will need to downgrade to ensure compatibility with DAHDI and Wanpipe.

### 1. Check the Current Kernel Version Running on Your System

To verify your current kernel version, run:

wide1800

If the output shows a version higher than the supported one, you need to downgrade to the supported version.

### 2. List Available Kernel Versions

Sometimes, the latest supported kernel may not be available in the package repository. Run the following command to check if the supported kernel version is available.

wide1800

If you do not see the latest supported version, run the following command to see lower supported versions:

wide1800

### 3. Install the Supported Kernel Version

Install the supported kernel using the following command:

wide1800]]>

### 4. Set the Downgraded Kernel as Default

Once installed, you need to update the GRUB bootloader to ensure that the downgraded kernel is used by default.

#### List Installed Kernels

Run the following command to list all installed kernel versions:

wide1800

The output will display available boot options. For example:

wide1800

#### Understanding the GRUB Indexing

- The main entry **Debian GNU/Linux** is at index **0**.
- The **Advanced options** submenu is at index **1**.
- Inside **Advanced options**, the first kernel is at **1>0**, the second at **1>1**, and so on.
- To boot into `6.1.0-32-amd64`, determine its position inside the **Advanced options** submenu. For example:

  - `6.1.0-33-amd64` → `1>0`
  - `6.1.0-32-amd64` → `1>1`
  - `6.1.0-28-amd64` → `1>2`

#### Modify GRUB Configuration

Edit the GRUB configuration file:

wide1800

**Option 1**: Using GRUB Indexing.

Find the line:`GRUB_DEFAULT=0 to`  and replace it with: `GRUB_DEFAULT="1>1"`

**Option 2:** Using the Exact Kernel Name.

If you prefer to specify the exact kernel name instead of an index, use the full menu entry name as shown in the `grep "menuentry "` output:

wide1800Debian GNU/Linux, with Linux 6.1.0-32-amd64"]]>

#### Update GRUB

Update GRUB with the following command:

wide1800

### 5. Reboot and Verify Kernel Version

Reboot your system:

After the system reboots, confirm that the correct kernel version is in use.

wide1800

# DAHDI CARD Configuration

Refer to following document for the DAHDI card configurations.

PBX GUI - DAHDI Configs
