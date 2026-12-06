---
title: 'features: Features Configuration¶'
source: https://docs.asterisk.org/Asterisk_20_Documentation/API_Documentation/Module_Configuration/features/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-06'
---

# features: Features Configuration

This configuration documentation is for functionality provided by features.

## Configuration File: features.conf

### [globals]:

### Since

12.0.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [atxferabort](#atxferabort) | Custom | \*1 | false | Digits to dial to abort an attended transfer attempt |  |
| atxfercallbackretries | Custom | 2 | false | Number of times to re-attempt dialing a transfer destination | 12.0.0 |
| [atxfercomplete](#atxfercomplete) | Custom | \*2 | false | Digits to dial to complete an attended transfer |  |
| [atxferdropcall](#atxferdropcall) | Custom | 0 | false | Hang up the call entirely if the attended transfer fails | 12.0.0 |
| atxferloopdelay | Custom | 10 | false | Seconds to wait between attempts to re-dial transfer destination | 12.0.0 |
| atxfernoanswertimeout | Custom | 15 | false | Seconds to wait for attended transfer destination to answer | 12.0.0 |
| [atxferswap](#atxferswap) | Custom | \*4 | false | Digits to dial to toggle who the transferrer is currently bridged to during an attended transfer |  |
| [atxferthreeway](#atxferthreeway) | Custom | \*3 | false | Digits to dial to change an attended transfer into a three-way call |  |
| courtesytone | Custom |  | false | Sound to play when automon or automixmon is activated | 12.0.0 |
| featuredigittimeout | Custom | 1000 | false | Milliseconds allowed between digit presses when entering a feature code. | 12.0.0 |
| [pickupexten](#pickupexten) | Custom | \*8 | false | Digits used for picking up ringing calls |  |
| pickupfailsound | Custom |  | false | Sound to play to picker when a call cannot be picked up | 12.0.0 |
| pickupsound | Custom |  | false | Sound to play to picker when a call is picked up | 12.0.0 |
| recordingfailsound | Custom |  | false | Sound to play when automon or automixmon is attempted but fails to start | 12.0.0 |
| transferannouncesound | Custom | pbx-transfer | false | Sound that is played to the transferer when a transfer is initiated. If empty, no sound will be played. | 16.29.0, 18.15.0, 19.7.0 |
| transferdialattempts | Custom | 3 | false | Number of dial attempts allowed when attempting a transfer | 13.1.0 |
| transferdigittimeout | Custom | 3 | false | Seconds allowed between digit presses when dialing a transfer destination | 12.0.0 |
| transferinvalidsound | Custom | privacy-incorrect | false | Sound that is played when an incorrect extension is dialed and the transferer has no attempts remaining. | 13.1.0 |
| transferretrysound | Custom | pbx-invalid | false | Sound that is played when an incorrect extension is dialed and the transferer should try again. | 13.1.0 |
| xferfailsound | Custom | beeperr | false | Sound to play to a transferee when a transfer fails | 12.0.0 |
| [xfersound](#xfersound) | Custom | beep | false | Sound to play to during transfer and transfer-like operations. | 12.0.0 |

#### Configuration Option Descriptions

##### atxferabort

This option is only available to the transferrer during an attended transfer operation. Aborting a transfer results in the transfer being cancelled and the original parties in the call being re-bridged.

##### atxfercomplete

This option is only available to the transferrer during an attended transfer operation. Completing the transfer with a DTMF sequence is functionally equivalent to hanging up the transferrer channel during an attended transfer. The result is that the transfer target and transferees are bridged.

##### atxferdropcall

Since: 12.0.0

When this option is set to 'no', then Asterisk will attempt to re-call the transferrer if the call to the transfer target fails. If the call to the transferrer fails, then Asterisk will wait *atxferloopdelay* milliseconds and then attempt to dial the transfer target again. This process will repeat until *atxfercallbackretries* attempts to re-call the transferrer have occurred.

When this option is set to 'yes', then Asterisk will not attempt to re-call the transferrer if the call to the transfer target fails. Asterisk will instead hang up all channels involved in the transfer.

##### atxferswap

This option is only available to the transferrer during an attended transfer operation. Pressing this DTMF sequence will result in the transferrer swapping which party he is bridged with. For instance, if the transferrer is currently bridged with the transfer target, then pressing this DTMF sequence will cause the transferrer to be bridged with the transferees.

##### atxferthreeway

This option is only available to the transferrer during an attended transfer operation. Pressing this DTMF sequence will result in the transferrer, the transferees, and the transfer target all being in a single bridge together.

##### pickupexten

In order for the pickup attempt to be successful, the party attempting to pick up the call must either have a *namedpickupgroup* in common with a ringing party's *namedcallgroup* or must have a *pickupgroup* in common with a ringing party's *callgroup*.

##### xfersound

Since: 12.0.0

This sound will play to the transferrer and transfer target channels when an attended transfer completes. This sound is also played to channels when performing an AMI 'Bridge' action.

### [featuremap]: DTMF options that can be triggered during bridged calls

### Since

12.0.0

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| [atxfer](#atxfer) | Custom |  | false | DTMF sequence to initiate an attended transfer | 12.0.0 |
| [automixmon](#automixmon) | Custom |  | false | DTMF sequence to start or stop MixMonitor on a call | 12.0.0 |
| [automon](#automon) | Custom |  | false | DTMF sequence to start or stop Monitor on a call |  |
| [blindxfer](#blindxfer) | Custom | # | false | DTMF sequence to initiate a blind transfer | 12.0.0 |
| [disconnect](#disconnect) | Custom | \* | false | DTMF sequence to disconnect the current call |  |
| [parkcall](#parkcall) | Custom |  | false | DTMF sequence to park a call | 12.0.0 |

#### Configuration Option Descriptions

##### atxfer

Since: 12.0.0

The transferee parties will be placed on hold and the transferrer may dial an extension to reach a transfer target. During an attended transfer, the transferrer may consult with the transfer target before completing the transfer. Once the transferrer has hung up or pressed the *atxfercomplete* DTMF sequence, then the transferees and transfer target will be bridged.

##### automixmon

Since: 12.0.0

This will cause the channel that pressed the DTMF sequence to be monitored by the 'MixMonitor' application. The format for the recording is determined by the *TOUCH\_MIXMONITOR\_FORMAT* channel variable. If this variable is not specified, then 'wav' is the default. The filename is constructed in the following manner:

prefix-timestamp-suffix.fmt

where prefix is either the value of the *TOUCH\_MIXMONITOR\_PREFIX* channel variable or 'auto' if the variable is not set. The timestamp is a UNIX timestamp. The suffix is either the value of the *TOUCH\_MIXMONITOR* channel variable or the callerID of the channels if the variable is not set.

To play a periodic beep while this call is being recorded, set the *TOUCH\_MIXMONITOR\_BEEP* to the interval in seconds. The interval will default to 15 seconds if invalid. The minimum interval is 5 seconds.

To override the default MixMonitor options 'b', the *TOUCH\_MIXMONITOR\_OPTIONS* channel variable can be used. If both *TOUCH\_MIXMONITOR\_BEEP* and *TOUCH\_MIXMONITOR\_OPTIONS* are set, the *TOUCH\_MIXMONITOR\_OPTIONS* will take precedence.

##### automon

This will cause the channel that pressed the DTMF sequence to be monitored by the 'Monitor' application. The format for the recording is determined by the *TOUCH\_MONITOR\_FORMAT* channel variable. If this variable is not specified, then 'wav' is the default. The filename is constructed in the following manner:

prefix-timestamp-suffix.fmt

where prefix is either the value of the *TOUCH\_MONITOR\_PREFIX* channel variable or 'auto' if the variable is not set. The timestamp is a UNIX timestamp. The suffix is either the value of the *TOUCH\_MONITOR* channel variable or the callerID of the channels if the variable is not set.

To play a periodic beep while this call is being recorded, set the *TOUCH\_MONITOR\_BEEP* to the interval in seconds. The interval will default to 15 seconds if invalid. The minimum interval is 5 seconds.

##### blindxfer

Since: 12.0.0

The transferee parties will be placed on hold and the transferrer may dial an extension to reach a transfer target. During a blind transfer, as soon as the transfer target is dialed, the transferrer is hung up.

##### disconnect

Entering this DTMF sequence will cause the bridge to end, no matter the number of parties present

##### parkcall

Since: 12.0.0

The parking lot used to park the call is determined by using either the *PARKINGLOT* channel variable or a configured value on the channel (provided by the channel driver) if the variable is not present. If no configured value on the channel is present, then '"default"' is used. The call is parked in the next available space in the parking lot.

### [applicationmap]: Section for defining custom feature invocations during a call

### Since

12.0.0

The applicationmap is an area where new custom features can be created. Items defined in the applicationmap are not automatically accessible to bridged parties. Access to the individual items is controlled using the *DYNAMIC\_FEATURES* channel variable. The *DYNAMIC\_FEATURES* is a '#' separated list of either applicationmap item names or featuregroup names.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
|  | Custom |  | false | A custom feature to invoke during a bridged call |  |

#### Configuration Option Descriptions

##### 

Each item listed here is a comma-separated list of parameters that determine how a feature may be invoked during a call

Example:

eggs = \*5,self,Playback(hello-world),default

This would create a feature called 'eggs' that could be invoked during a call by pressing the '\*5'. The party that presses the DTMF sequence would then trigger the 'Playback' application to play the 'hello-world' file. The application invocation would happen on the party that pressed the DTMF sequence since 'self' is specified. The other parties in the bridge would hear the 'default' music on hold class during the playback.

In addition to the syntax outlined in this documentation, a backwards-compatible alternative is also allowed. The following applicationmap lines are functionally identical:

eggs = \*5,self,Playback(hello-world),default

eggs = \*5,self,Playback,hello-world,default

eggs = \*5,self,Playback,"hello-world",default

### [featuregroup]: Groupings of items from the applicationmap

### Since

12.0.0

Feature groups allow for multiple applicationmap items to be grouped together. Like with individual applicationmap items, feature groups can be part of the *DYNAMIC\_FEATURES* channel variable. In addition to creating groupings, the feature group section allows for the DTMF sequence used to invoke an applicationmap item to be overridden with a different sequence.

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
|  | Custom |  | false | Applicationmap item to place in the feature group |  |

#### Configuration Option Descriptions

##### 

Each item here must be a name of an item in the applicationmap. The argument may either be a new DTMF sequence to use for the item or it may be left blank in order to use the DTMF sequence specified in the applicationmap. For example:

eggs => \*1

bacon =>

would result in the applicationmap items 'eggs' and 'bacon' being in the featuregroup. The former would have its default DTMF trigger overridden with '\*1' and the latter would have the DTMF value specified in the applicationmap.

### Generated Version

This documentation was generated from Asterisk branch 20 using version GIT
