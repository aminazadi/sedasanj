---
title: FreePBX Open Source - Configuring a Grandstream GXW-410X Device to act as an
  FXO Gateway
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/11731094/FreePBX+Open+Source+-+Configuring+a+Grandstream+GXW-410X+Device+to+act+as+an+FXO+Gateway
system: freepbx
component: FreePBX Open Source - Grandstream
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

The Grandstream GXW-410x devices are inexpensive devices that allow you to connect ordinary phone lines to a FreePBX/Asterisk phone system and use those phone lines to make and receive calls.  Each line can support one telephone call.  You will not be able to use call waiting or three way calling from the phone company to have more than one call on a single phone line.  However, you can use FreePBX/Asterisk to conference separate lines together to make a conference calls.  The phone company can set-up multiple phone lines in a rotation, so that if one is busy, the call will ring in on the next available line.

Two models are available.  The GXW-4104 allows you to connect up to four phone lines.  The GXW-4108 allows you to connect up to 8 phone lines.  These instructions are written assuming that you'll use the GXW-4104, but the same instructions will apply to the GXW-4108.

# 1. Log-in

Access the GXW-4104’s web interface by typing it’s IP address into a browser on the same network.  The default password is “admin” (without the quotes).

NOTE:  Due to firmware changes made by Grandstream since this guide was written, the options listed below have been reorganized into different locations.  They're still there, but you'll have to hunt for them.

# 2.  Set a static IP address

You’ll generally want to assign the GXW-4104 to a static IP address.  Do so by changing the following settings:

Basic Settings:

**IP Address:**

            Check “Statically configured as:”

                        IP Address:  192.168.1.50

                        Subnet Mask: 255.255.255.0

                        Default Router: 192.168.1.1

                        DNS Server 1: 8.8.8.8

                        DNS Server 2: 8.8.4.4

(Change these to give the GXW-4104 a unique IP address on your system and to match the IP address of your router and your preferred DNS Servers).

**Time Zone:**  GMT -8:00 (US Pacific Time,Los Angeles)

(Set this to your time zone).

# 3.  Change the default Admin password and configure auto updating:

Advanced Settings:

**Admin Password:**  \*\*WHATEVERYOUWANT

            Firmware Upgrade and Provisioning:

            Upgrade via:  Check HTTP

            Firmware Server Path:  [firmware.grandstream.com](http://firmware.grandstream.com)

            Automatic Upgrade:  Yes  (10080 minutes)

# 4.  Perform an FXO Line Test

You’ll generally want to perform an FXO Impedence test on every line that is connected.  Doing this test will substantially reduce any echo that you may experience on the lines.  Do this test after you connect all of your phone lines.

FXO Line Test:

Click “Test 1” on Line #1.

Under “Test Parameters,” click “Yes” to the right of “Apply test results automatically.”  Click Update.  Reboot.

Log back in and go to the same page.  Click “Start Test.”

The test results should show up on the “FXO Lines” tab under AC Termination Impedence.

Ten minutes later, repeat the sequence by unchecking Test 1 on Line 1 and checking Test 1 on Line 2, and then on Line 3, Line 4, etc.  You can skip any line that is not connected.

When finished, uncheck all boxes, update, and reboot.

# 5.  Configure the GXW-4104 for use with your PBX.

Make the following changes:

**FXO Lines** Tab (at top of configuration screen):

**FXO Termination:**

1. AC Termination Impedence:  (This entry comes from the FXO Line Test, above.  You don’t need to change it.)

**Channel Dialing to PSTN:**

1. Stage Method:  ch1-4:1;

**Note**:  This entry sets up the GXW-4104 to use 1-stage dialing.  With a PBX, you’ll normally want one-stage dialing.

2. Min Delay Before Dialing Out:

[ch1-4:1300](http://ch1-4:1300/);

**Note**:  This entry changes the amount of time that the GXW-4104 will wait after picking up the phone and before dialing out.  I changed this because I sometimes have a delay before getting a dial-tone.  You may not need to.

**Channel Dialing to VOIP**

1. Unconditional Call Forward:

                        User ID:  [ch1:2125551212;ch2:2125551213;ch3:2135551214;ch4:2125551215](http://ch1:2125551212;ch2:2125551213;ch3:2135551214;ch4:2125551215/);

**NOTE**:  These are the phone numbers that the GXW-4104 will send to your PBX to identify which phone # is ringing when a call comes in.  In the PBX, you will set-up inbound routes with these numbers listed as your DID.  If you want all calls to be routed the same way on all lines, you could put the same number for each channel and then just create one inbound route (i.e. [ch1-4:2125551212](http://ch1-4:2125551212/)).

                        SIP Server:  ch1-4:p1;

                        Sip Destination Port:  [ch1-4:5060](http://ch1-4:5060/);

**PSTN to VIP Caller ID Setting:**

1. Number of Rings Before Pickup:  ch1-4:2;

Note:  This is the number of rings that the system will wait to receive a Caller ID before passing the call along. Normally, Caller ID is delivered between the first and second rings, and so 2 rings should be sufficient.  If a caller ID is delivered, the system will stop waiting and pass the call immediately.  If you don’t have caller ID, you should change this to 1, so that your calls are delivered more quickly (i.e., ch1-4:1;).

**T.38 Setting:**

1. T.38 Setting:  change mode= to 2.

**Channels** Tab (at top of configuration screen):

**Phone Number Settings:**

You have two choices here:

Choice #1:  If you want each phone line to have its own trunk, you can set-up four different trunks in FreePBX, and then set-up each outbound route to specify which lines get which outgoing calls in which order.  Set the phone # settings as follows:

1. 1      GXWT1           GXWT1           password         Profile 1
2. 2      GXWT2           GXWT2           password         Profile 1
3. 3      GXWT3           GXWT3           password         Profile 1
4. 4      GXWT4           GXWT4           password         Profile 1

Choice #2:  If you want all phone lines to come in and go out on a single trunk.  This means that your PBX will have one trunk, and the GXW-4104 will decide which line to send calls out.  Generally, the GXW-4104 will send out all calls in accordance with your round-robin settings (see below), by using the highest numbered line in the round robin first.

Ch        SIP User ID     Auth. ID           Authen Pwd     Profile ID

1. 1      GXWT1           GXWT1           password         Profile 1
2. 2      GXWT1           GXWT1           password         Profile 1
3. 3      GXWT1           GXWT1           password         Profile 1
4. 4      GXWT1           GXWT1           password         Profile 1

If all lines use the same trunk, make sure that the trunk has insecure=port in the trunk settings!  If not lines 2-4 may not ring into the system.

**Note**: To avoid conflicts, be sure that no other devices (phones), extensions, or trunks use these SIP User ID or Auth. ID.  Also, change “password” to whatever password you want to use for this Trunk in FreePBX.

**Channel Voice Setting:**

1. TX to PSTN Audio Gain (db):  ch1-4:0;
2. RX from PSTN Audio Gain (db):  ch1-4:6;

**Note**:  You may have to adjust the figures above.  TX is the volume of the audio sent from the microphone of your phone to the ordinary phone line.  RX is the audio sent from the phone company to the speaker of my telephone.

**Channel Specific Setting:**

1. DTMF Methods:  ch1-4:2;

**Port Scheduling Schema (VOIP->PSTN)**

1. Round-Robin and/or Flexible:

You have two choices here:

Choice #1:  If you want each phone line to have its own trunk, you can set-up four different trunks in FreePBX, and then set-up each outbound route to specify which lines get which outgoing calls in which order.  Set Round Robin as follows:

Round-Robin and/or Flexible:  [rr:1;rr:2;rr:3;rr:4](http://rr:1;rr:2;rr:3;rr:4/);

Choice #2:  If you want all phone lines to come in and go out on a single trunk.  This means that your PBX will have one trunk, and the GXW-4104 will decide which line to send calls out.  Generally, the GXW-4104 will send out all calls in accordance with your round-robin settings (see below), by using the highest numbered line in the round robin first.  Set the Round Robin as follows:

Round-Robin and/or Flexible:  [rr:1-4](http://rr:1-4/);

1. Prefix to Specify Port: 99

**Dial-Plan** Tab (at top of configuration screen):

**Call Routing/Dial Plan (1 Stage Dialing Only) and Dial Settings**

1. PSTN Outgoing Dial Plan:  {[x\*]+}

**Note**:  This will allow the dialing of feature codes that begin with \*.  If you want to allow leading #s, don’t make it x\*#, instead separate it out:  {[x\*]+|[x#]+}

2. DTMF Digit Length (X10ms):  ch1-4:10;

**Profile 1** Tab (at top of configuration screen):

**Profile Name:**  FreePBX

**Note**:  You can name this whatever you want.

**SIP Server:** 192.168.1.55

**Outbound Proxy:**  192.168.1.55

**Note**:  Replace 192.168.1.55 with the IP address of your PBX.

**SIP Registration:**  No

**Note**:  If the GXW-4104 will not have a static IP address, then you’ll want the GXW to register with FreePBX/Asterisk.  In that case, make SIP registration “Yes,” and change the trunk settings in FreePBX to host=dynamic.

**Register Expiration:**  5

**Note**: If you do enable registration, you'll want to make the registration short (like 5 minutes) so that if you reboot your PBX, the GXW-4104 will re-register quickly.

# 6.  Configure a Trunk in FreePBX:

**General Settings**

**Trunk Name:**  GXW4104-1

**Outbound Caller ID:**  2125551212

**Note**: You can put whatever you want here.  It will not have any impact on your actual caller ID, but it may affect what appears in Call Detail Records.

**CID Options:**  Allow Any CID

**Dialed Number Manipulation Rules:**

18882472425,411,

1212,,NXXXXXX

1,,NXXXXXXXXX

**Note**: Change 212 to your local area code to allow 7-digit dialing.

**Outgoing Settings:**

**Trunk Name:**  GXWT1

**NOTE**: The trunk name above must match the username set in the channels tab of the GXW-4101, or calls that come in on the phone lines attached to the GXW-410x will not be accepted by Asterisk!

**Peer Details:**

type=friend

qualify=yes

secret=password

host=192.168.1.50

context=from-trunk

port=5060

dtmfmode=rfc2833

canreinvite=no

disallow=all

allow=ulaw

Notes:

1. Change 192.168.1.50 above to the IP address of your GXW-4104.
2. If you set SIP Registration in the GXW-4104 settings to “Yes,” then you should change the host setting, above to “host=dynamic” and delete the port= line.
3. If don’t want to program GXW with username and password, can add “insecure=invite”.
4. If you want to use a single trunk to receive calls from all lines on the GXW, then delete port=5060 and add “insecure=port".  Otherwise, create a second trunk for Line 2, Line 3, Line 4, and so on, but replace "port=5060" with "port=5062" for line 2, "port=5064" for line 3, "port=5066" for line 4, and so on.

# 7.  Configure an Inbound Route in FreePBX

Description:  WhateverYouWantHere

DID Number:  2125551212

Set Destination:  WhateverYouWantHere

**Note**: Change 2125551212 to whatever numbers you entered in the GXW-4104 for **Channel Dialing to VOIP/**1.Unconditional Call Forward.

Create an additional inbound route for each phone number you entered in that field.

# 8.  Configure an Outbound Route in FreePBX

**Route Name:**  WhateverYouWantHere

**Dial Patterns:**  Here enter the patterns that you will dial to reach this trunk.  See the Outbound Routes Module documentation (\*\*ADD LINK), the Trunks Module documentation, and the tooltip that appears for this field for more details.

**Trunk Sequence:**GXW4104-1

Discussions may be held at <http://community.freepbx.org>
