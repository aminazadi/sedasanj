---
title: FreePBX Open Source - Asterisk Manager Class
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10551537/FreePBX+Open+Source+-+Asterisk+Manager+Class
system: freepbx
component: FreePBX Open Source - 2.10 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

14falsedefaultlisttrue

The asterisk manager class (Stored in the global variable $astman) allows a module to directly access and manipulate Asterisk.

### Initial Setup

The Asterisk Manager Class can be initiated in FreePBX by first running

wide1800

Once this is done you will have full access to the asterisk manager list of commands below:

### List of Commands

#### Check if Asterisk is connected

wide1800connected();]]>

#### Set Absolute Timeout

wide1800AbsoluteTimeout($channel, $timeout);]]>

#### Execute Command

wide1800Command($command, $actionid=NULL);]]>

#### Check Extension Status

wide1800ExtensionState($exten, $context, $actionid = NULL);]]>

#### Get Channel Variable

wide1800GetVar($channel, $variable, $actionid=NULL);]]>

#### Set Channel Variable

wide1800SetVar($channel, $variable, $value);]]>

#### MessageSend

wide1800MessageSend($to, $from, $body, $variable=null);]]>

#### Codecs

wide1800Codecs($type='audio');]]>

#### ConfbridgeKick

wide1800ConfbridgeKick($conference, $channel);]]>

#### ConfbridgeList

wide1800ConfbridgeList($conference);]]>

#### ConfbridgeListRooms

wide1800ConfbridgeListRooms()]]>

#### ConfbridgeLock

wide1800ConfbridgeLock($conference)]]>

#### ConfbridgeMute

wide1800ConfbridgeMute($conference,$channel);]]>

#### ConfbridgeSetSingleVideoSrc

wide1800ConfbridgeSetSingleVideoSrc($conference,$channel);]]>

#### ConfbridgeStartRecord

wide1800ConfbridgeStartRecord($conference,$recordFile);]]>

#### ConfbridgeStopRecord

wide1800ConfbridgeStopRecord($conference);]]>

#### ConfbridgeUnlock

wide1800ConfbridgeUnlock($conference);]]>

#### ConfbridgeUnmute

wide1800ConfbridgeUnmute($conference,$channel);]]>

#### MeetmeList

wide1800MeetmeList($conference);]]>

#### MeetmeListRooms

wide1800MeetmeListRooms()]]>

#### MeetmeMute

wide1800MeetmeMute($meetme,$usernum);]]>

#### MeetmeUnmute

wide1800MeetmeUnmute($meetme,$usernum);]]>

#### Hangup Channel

wide1800Hangup($channel);]]>

#### List IAX Peers

wide1800IAXPeers();]]>

#### List available manager commands

wide1800ListCommands($actionid=NULL)]]>

#### Check Mailbox Message Count

wide1800
\*   NewMessages: 
\*   OldMessages: 
\*
\* @link http://www.voip-info.org/wiki-Asterisk+Manager+API+Action+MailboxCount
\* @param string $mailbox Full mailbox ID @
\*/
$astman->MailboxCount($mailbox, $actionid=NULL);]]>

#### Check Mailbox

wide1800
\*   Waiting: 
\*
\* @link http://www.voip-info.org/wiki-Asterisk+Manager+API+Action+MailboxStatus
\* @param string $mailbox Full mailbox ID @
\* @param string $actionid message matching variable
\*/
$astman->MailboxStatus($mailbox, $actionid=NULL);]]>

#### Monitor a channel

wide1800Monitor($channel, $file=NULL, $format=NULL, $mix=NULL);]]>

#### Originate Call

wide1800 value array of what ever you want to pass in
\*/
$astman->Originate();]]>

#### List Parked Calls

wide1800ParkedCalls($actionid=NULL);]]>

#### Queue Add

wide1800QueueAdd($queue, $interface, $penalty=0);]]>

#### Queue Remove

wide1800QueueRemove($queue, $interface);]]>

#### Queues

wide1800Queues();]]>

#### Queue Status

wide1800QueueStatus($actionid=NULL);]]>

#### Redirect

wide1800Redirect($channel, $extrachannel, $exten, $context, $priority);]]>

#### List SIP Peers

wide1800SIPpeers();]]>

#### Channel Status

wide1800Status($channel, $actionid=NULL);]]>

#### Stop monitoring a channel

wide1800StopMonitor($channel);]]>

#### Log a message

wide1800log($message, $level = 1);]]>

#### Add event handler

wide1800add\_event\_handler($event, $callback);]]>

#### Enable/Disable Sending of events to this manager

wide1800Events($eventmask);]]>

#### Process Event

wide1800process\_event($parameters);]]>

#### Show All Database Entries (Or by Family)

wide1800value
\*/
$astman->database\_show($family='')]]>

#### Add an Entry to the Asterisk Database

wide1800database\_put($family, $key, $value)]]>

#### Get an entry from the asterisk database

wide1800database\_get($family, $key);]]>

#### Delete an entry from the asterisk database

wide1800database\_del($family, $key)]]>

#### Delete a family from the asterisk database

wide1800database\_deltree($family)]]>

#### Function Exists

wide1800func\_exists($func)]]>

#### Application Exists

wide1800app\_exists($app)]]>

#### Module Loaded

wide1800mod\_loaded($mod)]]>

#### Set Global Variable

wide1800set\_global($var, $val)]]>

#### Reload

wide1800Reload($module=NULL, $actionid=NULL)]]>

#### Start Mixmonitor

wide1800mixmonitor($channel, $file, $options='', $postcommand='', $actionid=NULL)]]>

#### Stop Mixmonitor

wide1800stopmixmonitor($channel, $actionid=NULL)]]>
