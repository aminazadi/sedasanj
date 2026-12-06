---
title: FreePBX Open Source - Extensions Class (Manipulating Dialplan)
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584358/FreePBX+Open+Source+-+Extensions+Class+Manipulating+Dialplan
system: freepbx
component: FreePBX Open Source - 2.10 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

## Introduction

The Extensions class is not included by any module. It is passed during Apply Config changes to the BMO function BMO Hooks#DialplanHooks or <moduleraw>\_get\_config if using functions.inc.php

## Core Methods

### add

Add a new entry to the extensions\_additional file

wide1800

#### Example

PHP

wide1800add('vmx, '555', '', new ext\_noop('Timeout: going to timeout dest'));
$ext->add('vmx, '555', '', new ext\_noop('Foo: Bar'));]]>

extensions\_additional

wide1800 5555,1,Noop(Timeout: going to timeout dest)
exten => 5555,n,Noop(Foo: Bar)]]>

### splice

wide1800splice($context, $exten, $priority\_number, new ext\_goto('1','s','ext-did'));
 \*         if $priority is not numeric, it will interpret it as a tag and try to inject
 \*         the command just prior to  the first instruction it finds with the specified tag
 \*         if it can't find the tag, it will inject it after the last instruction
 \* @method splice
 \* @param  string  $section           The context to splice
 \* @param  string  $extension         The extension to splice
 \* @param  string  $priority          if $priority is not numeric, it will
 \*                                    interpret it as a tag and try to inject
 \*                                    the command just prior to  the first instruction
 \*                                    it finds with the specified tag if it
 \*                                    can't find the tag, it will inject it after the last instruction
 \* @param  object  $command           Object of Extension
 \* @param  string  $new\_tag           New Priority tag to insert
 \* @param  integer $offset            Offset of label
 \* @param  boolean $fixmultiplelabels [description]
 \*/
function splice($section, $extension, $priority, $command, $new\_tag="", $offset=0, $fixmultiplelabels=false)  {]]>

#### Example

PHP

wide1800splice('my-context', 's', "dialapp", new \ext\_noop('This is inserted before priority dialapp'),'mypri');]]>

extensions\_additional

wide1800 s,n(mypri),Noop(This is inserted before priority dialapp)
exten => s,n(dialapp),Noop()]]>

PHP

wide1800splice($context, 's', "nodial", new \ext\_noop('This is inserted after priority nodial'),"mypri",1);]]>

extensions\_additional

wide1800 s,n(nodial),Noop()
exten => s,n(mypri),Noop(This is inserted after priority nodial)]]>

### replace

wide1800

### remove

wide1800

### addSectionComment

wide1800

### addSectionNoCustom

wide1800

### disableCustomContexts

wide1800

### addHint

wide1800

### addGlobal

wide1800

### addInclude

wide1800

### spliceInclude

wide1800

### ddSwitch

wide1800

### addExec

wide1800

## Dialplan Commands

### gosub

Jump to label, saving return address.

Jumps to the label specified, saving the return address.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_Gosub>

wide1800

#### Example

PHP

wide1800add('context', '555', '', ext\_gosub(1, '2', 'sub-record', 'arg'))]]>

extensions\_additional

wide1800 555,1,Gosub(sub-record-cancel,s,1(arg))]]>

### messagesend

Send a text message.

Send a text message. The body of the message that will be sent is what is currently set to `MESSAGE(body)`. The technology chosen for sending the message is determined based on a prefix to the `to` parameter.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_MessageSend>

wide1800

#### Example

PHP

wide1800add('context', '555', '', ext\_messagesend('to', 'from')]]>

extensions\_additional

wide1800 555,1,MessageSend(to,from)]]>

### return

Return from gosub routine.

Jumps to the last label on the stack, removing it. The return *value*, if any, is saved in the channel variable `GOSUB_RETVAL`.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_Return>

wide1800

### stackpop

Remove one address from gosub stack.

Removes last label on the stack, discarding it.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_StackPop>

wide1800

### gosubif

Conditionally jump to label, saving return address.

If the condition is true, then jump to labeliftrue. If false, jumps to labeliffalse, if specified. In either case, a jump saves the return point in the dialplan, to be returned to with a Return.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_GosubIf>

wide1800

### stasis

Invoke an external Stasis application.

Invoke a Stasis application.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_Stasis>

wide1800

### goto

Jump to a particular priority, extension, or context.

This application will set the current context, extension, and priority in the channel structure. After it completes, the pbx engine will continue dialplan execution at the specified location. If no specific *extension*, or *extension* and *context*, are specified, then this application will just set the specified *priority* of the current extension.

At least a *priority* is required as an argument, or the goto will return a `-1`,and the channel and call will be terminated.

If the location that is put into the channel information is bogus, and asterisk cannot find that location in the dialplan, then the execution engine will try to find and execute the code in the `i` (invalid) extension in the current context. If that does not exist, it will try to execute the `h` extension. If neither the `h`nor `i` extensions have been defined, the channel is hung up, and the execution of instructions on the channel is terminated. What this means is that, for example, you specify a context that does not exist, then it will not be possible to find the `h` or `i` extensions, and the call will terminate!

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_Goto>

wide1800

### gotoif

Conditional goto.

This application will set the current context, extension, and priority in the channel structure based on the evaluation of the given condition. After this application completes, the pbx engine will continue dialplan execution at the specified location in the dialplan. The labels are specified with the same syntax as used within the Goto application. If the label chosen by the condition is omitted, no jump is performed, and the execution passes to the next instruction. If the target location is bogus, and does not exist, the execution engine will try to find and execute the code in the `i` (invalid) extension in the current context. If that does not exist, it will try to execute the `h` extension. If neither the `h` nor `i` extensions have been defined, the channel is hung up, and the execution of instructions on the channel is terminated. Remember that this command can set the current context, and if the context specified does not exist, then it will not be able to find any 'h' or 'i' extensions there, and the channel and call will both be terminated!.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_GotoIf>

wide1800

### gotoiftime

Conditional Goto based on the current time.

This application will set the context, extension, and priority in the channel structure based on the evaluation of the given time specification. After this application completes, the pbx engine will continue dialplan execution at the specified location in the dialplan. If the current time is within the given time specification, the channel will continue at *labeliftrue*. Otherwise the channel will continue at *labeliffalse*. If the label chosen by the condition is omitted, no jump is performed, and execution passes to the next instruction. If the target jump location is bogus, the same actions would be taken as for `Goto`. Further information on the time specification can be found in examples illustrating how to do time-based context includes in the dialplan.

<https://wiki.asterisk.org/wiki/display/AST/Asterisk+15+Application_GotoIfTime>

wide1800

### while

wide1800

### endwhile

wide1800

### exitwhile

wide1800
