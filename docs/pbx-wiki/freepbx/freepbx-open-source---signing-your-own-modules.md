---
title: FreePBX Open Source - Signing your own modules
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10420868/FreePBX+Open+Source+-+Signing+your+own+modules
system: freepbx
component: FreePBX Open Source - Module Signing (Integrity validation)
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

### Using FreePBX Signed Keys

After your key has been signed by the FreePBX Master Key, you will be able to sign modules using the 'sign.php' script in the Devtools repo.

wide1800

If you don't have a key signed by FreePBX, you will need to specify which key you want to use to sign the package. You may still sign your packages, but they will appear as a Warning on FreePBX as 'Invalid Key'

wide1800
ssb   2048R/19663421 2014-11-17
[root@localhost devtools]# ./sign.php /var/www/html/admin/modules/paging E407B7AB
Signing /var/www/html/admin/modules/paging with E407B7AB
        Generating file list...
        Signing /var/www/html/admin/modules/paging/module.sig..
Done
[root@localhost devtools]#]]>

To get the fingerprint keys:

wide1800
sub   2048R/18F01234 2018-01-28]]>

The fingerprint key will be : **96878C7428F9D098**

It is expected that you tar the module directory up and distribute as normal, with the module.sig file included.

### Using Local Keys

If your key is **not** signed by the FreePBX Master Key, you can create a system-specific signature by running sign.php with the extra parameter '--local', as below:

wide1800

### Create a shortcut to sign

If you want to make a cmd line to sign your module, you can create a new file (**sign**) in **/usr/bin/** and put this code like this:

wide1800

Next, change privileges like this:

wide1800

Next, you can use it like this.

wide1800

### Local Key Walkthrough

If you want to sign a module on your own system so it is protected against unauthorized tampering, here is an example of how to do it.

Note that these commands **must be run as root** on your machine.

#### Key Generation

Generate a key as per GPG Key Generation HowTo, or use your own key. You only need to run the 'gpg --gen-key' command, there is no need to push it out to the Web Of Trust.

#### Toolkit

Download the 'devtools' toolkit from <http://github.com/FreePBX/devtools>. This contains scripts and helpers that are used to sign modules. This should be placed in /usr/src/devtools

wide1800

#### Sign the module

As this key is NOT signed by the FreePBX Development Team, the signing tool can not automatically detect which key to use.  You need to specify the key on the command line.

wide1800

### Complete Session walkthrough

wide1800  = key expires in n days
      w = key expires in n weeks
      m = key expires in n months
      y = key expires in n years
Key is valid for? (0) 0
Key does not expire at all
Is this correct? (y/N) y
GnuPG needs to construct a user ID to identify your key.
Real name: Test Key
Email address: test@example.com
Comment: Test key to demonstrate local signing
You selected this USER-ID:
    "Test Key (Test key to demonstrate local signing) "
Change (N)ame, (C)omment, (E)mail or (O)kay/(Q)uit? O
You need a Passphrase to protect your secret key.
You don't want a passphrase - this is probably a \*bad\* idea!
I will do it anyway.  You can change your passphrase at any time,
using this program with the option "--edit-key".
We need to generate a lot of random bytes. It is a good idea to perform
some other action (type on the keyboard, move the mouse, utilize the
disks) during the prime generation; this gives the random number
generator a better chance to gain enough entropy.
We need to generate a lot of random bytes. It is a good idea to perform
some other action (type on the keyboard, move the mouse, utilize the
disks) during the prime generation; this gives the random number
generator a better chance to gain enough entropy.
gpg: key 464742D0 marked as ultimately trusted
public and secret key created and signed.
gpg: checking the trustdb
gpg: 3 marginal(s) needed, 1 complete(s) needed, PGP trust model
gpg: depth: 0  valid:   2  signed:   0  trust: 0-, 0q, 0n, 0m, 0f, 2u
pub   2048R/464742D0 2016-11-29
      Key fingerprint = 0F5C ACDF 5BCA 939D 68CD  CAAC 1838 1192 4647 42D0
uid                  Test Key (Test key to demonstrate local signing) 
sub   2048R/7E11F49B 2016-11-29
[root@sng7 ~]# cd /usr/src
[root@sng7 src]# git clone http://github.com/FreePBX
Cloning into 'devtools'...
remote: Counting objects: 11092, done.
remote: Compressing objects: 100% (7144/7144), done.
remote: Total 11092 (delta 4301), reused 10276 (delta 3763)
Receiving objects: 100% (11092/11092), 11.69 MiB | 600.00 KiB/s, done.
Resolving deltas: 100% (4301/4301), done.
[root@sng7 src]# devtools/sign.php /var/www/html/admin/modules/ponies --local 464742D0
Installing to local signing directory
Signing with 464742D0
        Generating file list...
        Signing /etc/freepbx.secure/ponies.sig..
Done
Tagging module for local signing...
Done
[root@sng7 src#]]]>

As mentioned above, you **must do this as root**, and it will fail if you try to do this as another user. This is to ensure that non-root users can't tamper with modules that the root user has deemed safe.
