---
title: FreePBX Open Source - Setting up a Development environment from the FreePBX
  Distro (v14 and V15)
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/12222525/FreePBX+Open+Source+-+Setting+up+a+Development+environment+from+the+FreePBX+Distro+v14+and+V15
system: freepbx
component: FreePBX Open Source - Setting up a Development environment from the FreePBX
  Distros
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

This is for the new SNG7 Distro using **PHP 5.6** only!

# Setup

If you already have the FreePBX distro installed then you already have the perfect environment to start FreePBX development. The steps below outline what you will need to do to be able to develop in FreePBX using the FreePBX distro:

wide1800

Note that 'sangoma-devel' is only available on **SNG7** based Distros. If you're using an older **SHMZ6** Distro, you will need to 'yum -y install git' instead.

wide1800> ~/.freepbxconfig
cd /usr/src
git clone https://github.com/FreePBX/scm/freepbx/devtools.git
cd /usr/src/devtools
./freepbx\_git.php --setup --mode=ssh --switch=release/15.0 --keys=freepbx]]>

There are two ways of synchronizing your machine with the main Git repository, ssh or https.  ssh is *significantly* faster, and is the recommended way, but you do need to grant access [to the SSH key of your development machine](https://git.freepbx.org/plugins/servlet/ssh/account/keys) with the FreePBX Git Repository.

If you are unsure of how, or unable to do so, remove the '--mode=ssh' parameter, and it will work purely over https.

At this point (regardless of ssh or https) you will be asked for your [FreePBX.org](http://freepbx.org/) username and password. This is so the setup script can iterate over the list of projects available, which is not available without a login.

wide1800

Make sure everything is symlinked correctly.

wide1800

Once that is complete you are now free to install the developer mode of FreePBX. Keep in mind that we blow away the entire webroot so that the symlinks are created correctly and so that there are duplicate files laying around.

wide1800

## Fixing Broken Modules

If after development mode has been setup you can check if any modules are broken by querying FreePBX like so:

wide1800

If any Broken Module are found, you can attempt to fix them individually by running:

wide1800 --switch=release/15.0
Update Dev SymLinks? [n]: y
chown -R asterisk:asterisk /usr/src/freepbx
fwconsole ma install 
fwconsole reload]]>

If you've got any issue with PM2, then do the same thing for a Broken module.

You can also fix all of them in a batch by using the fix\_broken\_modules.sh script

wide1800

Before running that script, make sure your Freepbx Username and Password are set in ~/.freepbxconfig.  Remember to remove them after this script to avoid having your credentials stored in plain text:

**~/.freepbxconfig**

wide1800

# Maintenance

## Adding your own custom module

If after development mode has been setup you wish to add your own module the steps are simple.

First change directories to the freepbx source directory

wide1800

Next you'll either need to checkout your module from your favorite VCS (VCS means git,svn or others). Or add it manually. Remember that the raw name of your module should be the folder name so dont try to get creative and have a module name of "mya@wsome!!Module&&"

wide1800

Lastly you'll want to run the linker. This process links your module folder into the framework modules folder which let's framework know your module exists

wide1800

Then tell framework to go update the symlinks. You'll also need to tell framework to go update the symlinks every time you add a new file!

wide1800

Set proper permissions

wide1800

Finally install your module!

wide1800

Don't forget to reload!

wide1800

## Updating all modules from GIT

Later down the line if you want to update everything in FreePBX from upstream simply run

wide1800

## Checking out (adding new modules)

If you want to checkout a single module run

wide1800 --switch=release/15.0
Update Dev SymLinks? [n]: y
chown -R asterisk:asterisk /usr/src/freepbx
fwconsole ma install 
fwconsole reload]]>

## Tricks and tips

Also, we can add some aliases in .bashrc file adding two lines like this:

wide1800

But, we can add whatever you want as alias in this file.  
Here, if we type **cdsrc**, we will go to the **/usr/src** dirzectory.  
The next login we will get these aliases

To read the freepbx debug logs directly, we can create a file under **/usr/local/bin/taildebug** with this content.

wide1800

Don't forget the privileges.

wide1800

Feel free to create some shortcuts as you want.
