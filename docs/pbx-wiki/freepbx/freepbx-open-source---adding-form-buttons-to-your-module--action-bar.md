---
title: FreePBX Open Source - Adding Form Buttons to Your Module (Action Bar)
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10420681/FreePBX+Open+Source+-+Adding+Form+Buttons+to+Your+Module+Action+Bar
system: freepbx
component: FreePBX Open Source - FreePBX 13 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

Please note that this is only available in FreePBX 13 and higher.

The FreePBX Action Bar was added in version 13, to allow for consistency throughout FreePBX. To get started adding or modifying your form submission buttons you can follow the steps below:

1. Add a getActionBar method to you module class

    array(
                           'name' => 'delete',
                           'id' => 'delete',
                           'value' => \_('Delete'),
                           'hidden' => ''
                       ),
                       'reset' => array(
                           'name' => 'reset',
                           'id' => 'reset',
                           'value' => \_('Reset'),
                           'hidden' => ''
                       ),
                       'submit' => array(
                           'name' => 'submit',
                           'id' => 'submit',
                           'value' => \_('Submit'),
                           'hidden' => ''
                       )
                   );
                   //Don't use empty here as 0 will return true which may not always be desired
                   if (!isset($request['extdisplay']) || trim($request['extdisplay']) == '') {
                       unset($buttons['delete']);
                   }
               break;
           }
           return $buttons;
       }]]>
2. Add a class to your form

   ]]>
3. If you form has a Delete button, add an attribute to your form called "data-fpbx-delete"

   &action=delete">]]>
4. Remove any buttons that show on your page as this is all handled via FreePBX now.
5. Note that the module will submit the page as using the action specified, whereas delete uses the data-fpbx-delete attribute.
