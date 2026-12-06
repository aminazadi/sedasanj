---
title: FreePBX Open Source - Sending Email
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650161/FreePBX+Open+Source+-+Sending+Email
system: freepbx
component: FreePBX Open Source - FreePBX 14 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

wide1800setFrom('myscript&example.com','Test Script');//Optional defaults to sysadmin from email or user@host
$mail->setSubject("This is a test email"); //optional default: Notification from FreePBX
$mail->setTo(array('jsmith@example.com' => 'James Smith', 'tango@example.com'));
$body = 'Spicy jalapeno bacon ipsum dolor amet andouille shoulder burgdoggen cow jowl. Shank ball tip jerky, venison cupim biltong turducken sirloin capicola hamburger';
$mail->setBody($body);
$mail->send();]]>
