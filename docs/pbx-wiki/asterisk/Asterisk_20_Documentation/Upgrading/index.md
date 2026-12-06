---
title: Upgrading to Asterisk 20¶
source: https://docs.asterisk.org/Asterisk_20_Documentation/Upgrading/
system: asterisk
component: Asterisk_20_Documentation
version: '20'
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Upgrading to Asterisk 20

## Functionality changes from Asterisk 19.0.0 to Asterisk 20.0.0

### New EXPORT function

- A new function, EXPORT, allows writing variables and functions on other channels, the complement of the IMPORT function.

### app\_amd

- An audio file to play during AMD processing can now be specified to the AMD application or configured in the amd.conf configuration file.

### app\_bridgewait

- Adds the n option so as not to answer the channel when the BridgeWait application is called.

### features

- The Bridge application now has the n "no answer" option that can be used to prevent the channel from being automatically answered prior to bridging.

### func\_strings

- Three new functions, TRIM, LTRIM, and RTRIM, are now available for trimming leading and trailing whitespace.

### res\_pjsip

- A new option named "peer\_supported" has been added to the endpoint option 100rel. When set to this option, Asterisk sends provisional responses reliably if the peer supports it. If the peer does not support reliable provisional responses, Asterisk sends them normally.

### Transfer feature

- The following capabilities have been added to the transfer feature:
- The transfer initiation announcement prompt can now be customized in features.conf.
- The TRANSFER\_EXTEN variable now can be set on the transferer's channel in order to allow the transfer function to automatically attempt to go to the extension contained in this variable, if it exists. The transfer context behavior is not changed (TRANSFER\_CONTEXT is used if it exists; otherwise the default context is used).

### app\_confbridge

- Adds the end\_marked\_any option which can be used to kick users from a conference after any marked user leaves (including marked users).

### db

- The DBPrefixGet AMI action now allows retrieving all of the DB keys beginning with a particular prefix.

### locks

- A new AMI event, DeadlockStart, is now available when Asterisk is compiled with DETECT\_DEADLOCKS, and can indicate that a deadlock has occured.

### res\_geolocation

- Added processing for the 'confidence' element.
- Added documentation to some APIs.
- removed a lot of complex code related to the very-off-nominal case of needing to process multiple location info sources.
- Create a new 'ast\_geoloc\_eprofile\_to\_pidf' API that just takes one eprofile instead of a datastore of multiples.
- Plugged a huge leak in XML processing that arose from insufficient documentation by the libxml/libxslt authors.
- Refactored stylesheets to be more efficient.
- Renamed 'profile\_action' to 'profile\_precedence' to better reflect it's purpose.
- Added the config option for 'allow\_routing\_use' which sets the value of the 'Geolocation-Routing' header.
- Removed the GeolocProfileCreate and GeolocProfileDelete dialplan apps.
- Changed the GEOLOC\_PROFILE dialplan function as follows:
- Removed the 'profile' argument.
- Automatically create a profile if it doesn't exist.
- Delete a profile if 'inheritable' is set to no.
- Fixed various bugs and leaks
- Updated Asterisk WiKi documentation.

Added 4 built-in profiles: "" "" "" "" The profiles are empty except for having their precedence set.

Added profile parameter "suppress\_empty\_ca\_elements" that will cause Civic Address elements that are empty to be suppressed from the outgoing PIDF-LO document.

You can now specify the location object's format, location\_info, method, location\_source and confidence parameters directly on a profile object for simple scenarios where the location information isn't common with any other profiles. This is mutually exclusive with setting location\_reference on the profile.

Added an 'a' option to the GEOLOC\_PROFILE function to allow variable lists like location\_info\_refinement to be appended to instead of replacing the entire list.

Added an 'r' option to the GEOLOC\_PROFILE function to resolve all variables before a read operation and after a Set operation.

### res\_musiconhold\_answeredonly

- This change adds an option, answeredonly, that will prevent music on hold on channels that are not answered.

### res\_pjsip

- TLS transports in res\_pjsip can now reload their TLS certificate and private key files, provided the filename of them has not changed.

### Applications

- added support for Danish syntax, playing the correct plural sound file dependen on where you have 1 or multipe messages based on the existing SE/NO code
- added that we set DIALEDPEERNUMBER on the outgoing channels so it is avalible in b(contentextensionline) this add the same behaviour as Dial

### Channel-agnostic MF support

- A SendMF application and PlayMF manager application are now included to send arbitrary standard R1 MF tones on the current channel or another specified channel.

### Core

- Bundled PJProject Build

The build process has been updated to make pjproject troubleshooting and development easier. See third-party/pjproject/README-hacking.md or https://wiki.asterisk.org/wiki/display/AST/Bundled+PJProject for more info.

### Handle non-standard Meter metric type safely

- A meter\_support flag has been introduced that defaults to true to maintain current behaviour. If disabled, a counter metric type will be used instead wherever a meter metric type was used, the counter will have a "\_meter" suffix appended to the metric name.

### MessageSend

- The MessageSend AMI action has been updated to allow the Destination and the To addresses to be provided separately. This brings the MessageSend manager command in line with the capabilities of the MessageSend dialplan application.

### ToneScan application

- A new application, ToneScan, allows for synchronous detection of call progress signals such as dial tone, busy tone, Special Information Tones, and modems.

### ami

- An AMI event now exists for "Wink".
- AMI events can now be globally disabled using the disabledevents [general] setting.

### app\_confbridge

- Added the hear\_own\_join\_sound option to the confbridge user profile to control who hears the sound\_join audio file. When set to 'yes' the user entering the conference and the participants already in the conference will hear the sound\_join audio file. When set to 'no' the user entering the conference will not hear the sound\_join audio file, but the participants already in the conference will hear the sound\_join audio file.
- Adds the CONFBRIDGE\_CHANNELS function which can be used to retrieve a list of channels in a ConfBridge, optionally filtered by a particular category. This list can then be used with functions like SHIFT, POP, UNSHIFT, etc.

### app\_dtmfstore

- New application which collects digits dialed and stores them into a specified variable.

### app\_mf

- Adds MF receiver and sender applications to support the R1 MF signaling protocol, including integration with the Dial application.
- Adds an option to ReceiveMF to cap the number of digits read at a user-specified maximum.

### app\_milliwatt

- The Milliwatt application's existing behavior is incorrect in that it plays a constant tone, which is not how digital milliwatt test lines actually work.

An option is added so that a proper milliwatt test tone can be provided, including a 1 second silent interval every 10 seconds. However, for compatability reasons, the default behavior remains unchanged.

### app\_morsecode

- Extends the Morsecode application by adding support for American Morse code and adds a configurable option for the frequency used in off intervals.

### app\_originate

- Codecs can now be specified for dialplan-originated calls, as with call files and the manager action. By default, only the slin codec is now used, instead of all the slin\* codecs.

### app\_playback

- A new option 'mix' is added to the Playback application that will play by filename and say.conf. It will look on the format of the name, if it is like say format it will play with say.conf if not it will play the file name.

### app\_queue

- Reload behavior in app\_queue has been changed so queue and agent stats are not reset during full app\_queue module reloads. The queue reset stats CLI command may still be used to reset stats while Asterisk is running.
- Add field to save the time value when a member enter a queue. Shows this time in seconds using 'queue show' command and the field LoginTime for responses for AMI the events.

The output for the CLI command `queue show` is changed by added a extra data field for the information of the time login time for each member.

- added that we set DIALEDPEERNUMBER on the outgoing channels so it is avalible in b(contentextensionline) this add the same behaviour as Dial
- Load queues and members from Realtime for AMI actions: QueuePause, QueueStatus and QueueSummary, Applications: PauseQueueMember and UnpauseQueueMember.
- Added a new AMI action: QueueWithdrawCaller This AMI action makes it possible to withdraw a caller from a queue back to the dialplan. The call will be signaled to leave the queue whenever it can, hence, it not guaranteed that the call will leave the queue.

Optional custom data can be passed in the request, in the WithdrawInfo parameter. If the call successfully withdrawn the queue, it can be retrieved using the QUEUE\_WITHDRAW\_INFO variable.

This can be useful for certain uses, such as dispatching the call to a specific extension.

- The m option now allows an override music on hold class to be specified for the Queue application within the dialplan.

### app\_queue.c

- Allow multiple files to be streamed for agent announcement.

### app\_queues

- adding support for playing the correct en/et for nordic languages
- Don't play sound\_thanks if there is no leading hold\_time message When the only announcement is hold time, and there is no hold time (0 min, 0 sec), asterisk will say "thank you for your patience"

### app\_read

- A new option allows the digit '#' to be read literally, rather than used exclusively as the input terminator character.

### app\_sendtext

- A ReceiveText application has been added that can be used in conjunction with the SendText application.

### app\_voicemail

- Add a new 'S' option to VoiceMail which prevents the instructions (vm-intro) from being played if a busy/unavailable/temporary greeting from the voicemail user is played. This is similar to the existing 's' option except that instructions will still be played if no user greeting is available.
- added support for Danish syntax, playing the correct plural sound file dependen on where you have 1 or multipe messages based on the existing SE/NO code
- The r option has been added, which prevents deletion of messages from VoiceMailMain, which can be useful for shared mailboxes.

### apps

- A new option 'mix' is added to the Playback application that will play by filename and say.conf. It will look on the format of the name, if it is like say format it will play with say.conf if not it will play the file name.

### ari

- Expose channel driver's unique id (which is the Call-ID for SIP/PJSIP) to ARI channel resources as 'protocol\_id'.

ASTERISK-30027

### ast\_coredumper

- New options: --pid= Allows specification of an Asterisk instance when trying to and the script can't determine it itself. --libdir= Allows specification of a non-standard installation directory containing the Asterisk modules. --(no-)rename Renames the coredump and the output files with readable timestamps. This is the default. Removed unneeded or confusing options: --append-coredumps --conffile --no-default-search --tarball-uniqueid Changed Variables: COREDUMPS is now just "/tmp/core!(\*.txt)" DATEFORMAT is renamed to DATEOPTS and defaults to '-u +%FT%H-%M-%SZ' Changed behavior: If you use 'running' or 'RUNNING' you no longer need to specify '--no-default-search' to ignore existing coredumps.

### cdr

- A new CDR option, channeldefaultenabled, allows controlling whether CDR is enabled or disabled by default on newly created channels. The default behavior remains unchanged from previous versions of Asterisk (new channels will have CDR enabled, as long as CDR is enabled globally).

### chan\_dahdi

- Previously, cadences were appended on dahdi restart, rather than reloaded. This prevented cadences from being updated and maxed out the available cadences if reloaded multiple times. This behavior is fixed so that reloading cadences is idempotent and cadences can actually be reloaded.
- A POLARITY function is now available that allows getting or setting the polarity on a channel from the dialplan.

### chan\_iax2

- ANI2 (OLI) is now transmitted over IAX2 calls as an information element.
- Both a secret and an outkey may be specified at dial time, since encryption is possible with RSA authentication.

### chan\_pjsip

- Add function PJSIP\_HEADERS() to get list of headers by pattern in the same way as SIP\_HEADERS() do.

Add ability to read header by pattern using PJSIP\_HEADER().

- added global config option "allow\_sending\_180\_after\_183"

Allow Asterisk to send 180 Ringing to an endpoint after 183 Session Progress has been send. If disabled Asterisk will instead send only a 183 Session Progress to the endpoint.

- Hook flash events can now be sent on a PJSIP channel if requested to do so.

### chan\_sip

- Session timers get removed on UPDATE Fix if Asterisk receives a SIP REFER with Session-Timers UAC that Asterisk maintains Session-Timers when sending UPDATE request

### chan\_sip.c

- resolve issue with pickup on device that uses "183" and not "180"

### channel\_internal\_api

- CHANNEL(lastcontext) and CHANNEL(lastexten) are now available for use in the dialplan.

### cli

- The "module refresh" command has been added, which allows unloading and then loading a module with a single command.
- A new CLI command 'dialplan eval function' has been added which allows users to test the behavior of dialplan function calls directly from the CLI.

### func\_channel

- Adds the CHANNEL\_EXISTS function to check for the existence of a channel by name or unique ID.

### func\_db

- The function DB\_KEYCOUNT has been added, which returns the cardinality of the keys at a specified prefix in AstDB, i.e. the number of keys at a given prefix.

### func\_env.c

- Two new functions, DIRNAME and BASENAME, are now included which allow users to obtain the directory or the base filename of any file.

### func\_evalexten

- This adds the EVAL\_EXTEN function which may be used to evaluate data at dialplan extensions.

### func\_framedrop

- New function to selectively drop specified frames in either direction on a channel.

### func\_json

- The JSON\_DECODE dialplan function can now be used to parse JSON strings, such as in conjunction with CURL for using API responses.

### func\_odbc

- A SQL\_ESC\_BACKSLASHES dialplan function has been added which escapes backslashes. Usage of this is dependent on whether the database in use can use backslashes to escape ticks or not. If it can, then usage of this prevents a broken SQL query depending on how the SQL query is constructed.

### func\_scramble

- Adds an audio scrambler function that may be used to distort voice audio on a channel as a privacy enhancement.

### func\_strings

- A new STRBETWEEN function is now included which allows a substring to be inserted between characters in a string. This is particularly useful for transforming dial strings, such as adding pauses between digits for a string of digits that are sent to another channel.

### func\_vmcount

- Multiple mailboxes may now be specified instead of just one.

### logger

- Added the ability to define custom log levels in logger.conf and use them in the Log dialplan application. Also adds a logger show levels CLI command.

### res\_agi

- Agi command 'exec' can now be enabled to evaluate dialplan functions and variables by setting the variable AGIEXECFULL to yes.

### res\_cliexec

- A new CLI command, dialplan exec application, has been added which allows dialplan applications to be executed at the CLI, useful for some quick testing without needing to write dialplan.

### res\_fax\_spandsp

- Adds support for spandsp 3.0.0.

### res\_geolocation

- Added res\_geolocation which creates the core capabilities to manipulate Geolocation information on SIP INVITEs.

### res\_parking

- An m option to Park and ParkAndAnnounce now allows specifying a music on hold class override.

### res\_pjproject

- In pjproject.conf you can now map pjproject log levels to the Asterisk TRACE log level. The default mappings have therefore changed so that only pjproject levels 3 and 4 are mapped to DEBUG and 5 and 6 are now mapped to TRACE. Previously 3, 4, 5, and 6 were all mapped to DEBUG.

### res\_pjsip

- A new transport option 'allow\_wildcard\_certs' has been added that when it and 'verify\_server' are both set to 'yes', enables verification against wildcards, i.e. '*.' in certs for common, and subject alt names of type DNS for TLS transport types. Names must start with the wildcard. Partial wildcards, e.g. 'f*.example.com' and 'foo.*.com' are not allowed. As well, names only match against a single level meaning '*.example.com' matches 'foo.example.com', but not 'foo.bar.example.com'.

### res\_pjsip\_geolocation

- Added res\_pjsip\_geolocation which gives chan\_pjsip the ability to use the core geolocation capabilities.

### res\_pjsip\_header\_funcs

- Add function PJSIP\_RESPONSE\_HEADERS() to get list of header names from 200 response, in the same way as PJSIP\_HEADERS() from the request.

Add function PJSIP\_RESPONSE\_HEADER() to read header from 200 response, in the same way as PJSIP\_HEADER() from the request.

### res\_pjsip\_pubsub

- A new resource\_list option, resource\_display\_name, indicates whether display name of resource or the resource name being provided for RLS entries. If this option is enabled, the Display Name will be provided. This option is disabled by default to remain the previous behavior. If the 'event' set to 'presence' or 'dialog' the non-empty HINT name will be set as the Display Name. The 'message-summary' is not supported yet.
- The Resource List Subscriptions (RLS) is dynamic now. The asterisk now updates current subscriptions to reflect the changes to the list on subscription refresh. If list items are added, removed, updated or do not exist anymore, the asterisk regenerates the resource list.

### res\_pjsip\_registrar

- Adds new PJSIP AOR option remove\_unavailable to either remove unavailable contacts when a REGISTER exceeds max\_contacts when remove\_existing is disabled, or prioritize unavailable contacts over other existing contacts when remove\_existing is enabled.

### res\_pjsip\_t38

- In res\_pjsip\_sdp\_rtp, the bind\_rtp\_to\_media\_address option and the fallback use of the transport's bind address solve problems sending media on systems that cannot send ipv4 packets on ipv6 sockets, and certain other situations. This change extends both of these behaviors to UDPTL sessions as well in res\_pjsip\_t38, to fix fax-specific problems on these systems, introducing a new option endpoint/t38\_bind\_udptl\_to\_media\_address.

### res\_rtp\_asterisk

- When the address of the STUN server (stunaddr) is a name resolved via DNS, the stunaddr will be recurringly resolved when the DNS answer Time-To-Live (TTL) expires. This allows the STUN server to change its IP address without having to reload the res\_rtp\_asterisk module.

### res\_tonedetect

- Arbitrary tone detection is now available through a WaitForTone application (blocking) and a TONE\_DETECT function (non-blocking).

### say.c

- Adds SAYFILES function to retrieve the file names that would be played by corresponding Say applications, such as SayDigits, SayAlpha, etc.

Additionally adds SayMoney and SayOrdinal applications.

### stasis\_channels

- Expose channel driver's unique id (which is the Call-ID for SIP/PJSIP) to ARI channel resources as 'protocol\_id'.

ASTERISK-30027
