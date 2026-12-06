---
title: FreePBX Open Source - Developing for UCP 14+
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14
system: freepbx
component: FreePBX Open Source - UCP Development
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

UCP for FreePBX 14 changed substantially. This is a working list of all the functions/methods and calls that can be used in UCP 14 from any module.

## File Structure

The file structure of a UCP module is very similar to that of FreePBX. Firstly create a UCP directory under your module. In there you'll need to create a new class called: Rawname.class.php

There should also be an assets folder, within the assets folder you can have images, css, less and js.

Any javascript files placed in the js folder will be included globally in all of UCP so be careful of conflicts with other libraries!!

Less and CSS will be merged and compiled on the fly. Less is also global so make sure that you aren't rewriting the entire interface which may cause issues for other modules. It's best to use CSS selectors in LESS files or CSS to contain your styling changes to your module only:

wide1800

## PHP Module Methods

| **Method** | **Description** | **Returns** |
| --- | --- | --- |
| [Developing for UCP 14+#getSimpleWidgetList](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#getSimpleWidgetList) | Widgets to add to left bar | array |
| [Developing for UCP 14+#getWidgetList](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#getWidgetList) | Widgets for page | array |
| [Developing for UCP 14+#getSimpleWidgetDisplay](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#%5BhardBreak%5DgetSimpleWidgetDisplay) | Get Simple Widget Display Content | array |
| [Developing for UCP 14+#getWidgetDisplay](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#getWidgetDisplay) | Get Widget display content | array |
| [Developing for UCP 14+#getWidgetSettingsDisplay](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#getWidgetSettingsDisplay) | Get widget settings display | array |
| [Developing for UCP 14+#getSimpleWidgetSettingsDisplay](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#getSimpleWidgetSettingsDisplay) | Get simple widget settings display | array |
| [Developing for UCP 14+#getUserSettingsDisplay](https://wiki-legacy.freepbx.org/pages/viewpage.action?pageId=78479865#DevelopingforUCP14+-getUserSettingsDisplay) | Display a tab in the user settings modal | array |
| [Developing for UCP 14+#poll](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#poll-(PHP)) | Used to send and get information to/from the UCP interface. On a 5 second interval | mixed |
| [Developing for UCP 14+#getChatHistory](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#getChatHistory) | Used to get chat history when a new chat window is created | array |

### getSimpleWidgetList

Get Side Bar Widgets List. This will group all widgets for this module's sidebar under the module's group.

**Generates:**

**Code:**

wide1800 "findmefollow",
        "display" => \_("Find Me / Follow Me"),
        "icon" => "fa fa-binoculars",
        "list" => array(
            "1000" => array(
                "display" => "Dev4",
            )
        )
    );
}]]>

**Array:**

| **Key** | **Type** | **Required** | **Notes** |  |  |
| --- | --- | --- | --- | --- | --- |
| rawname | string | Yes | module rawname |  |  |
| display | string | Yes | The Widget Main Title |  |  |
| icon | string | Yes | The Widget Icon |  |  |
| list | array | Yes | List of Widgets this module provides |  |  |
| **|\_\_(ID)\_\_>** | **Key** | **Type** | **Keys** | **Required** | **Notes** |
|  | display | string |  | Yes | The widget sub title |
|  | description | string |  | No | The widget description |
|  | hasSettings | boolean |  | No | Set to true if this widget has settings. This will make the cog (gear) icon display on the widget display |
|  | icon | string |  | No | If set the widget in on the side bar will use this icon instead of the main icon |
|  | dynamic | boolean |  | No | If set to true then this widget can be added multiple times |

### getWidgetList

Get the Widget List provided by this module. Grouped by this module.

**Generates:**

**Code:**

wide1800 "findmefollow",
        "display" => \_("Find Me / Follow Me"),
        "icon" => "fa fa-binoculars",
        "list" => array(
            "1000" => array(
                "display" => "Dev4",
                "hasSettings" => true,
                "defaultsize" => array("height" => 2, "width" => 3)
            )
        )
    );
}]]>

**Array:**

| **Key** | **Type** | **Required** | **Notes** |  |  |
| --- | --- | --- | --- | --- | --- |
| rawname | string | Yes | module rawname |  |  |
| display | string | Yes | The Widget Main Title |  |  |
| icon | string | Yes | The Widget Icon |  |  |
| list | array | Yes | List of Widgets this module provides |  |  |
| **|\_\_(ID)\_\_>** | **Key** | **Type** | **Keys** | **Required** | **Notes** |
|  | display | string |  | Yes | The widget sub title |
|  | description | string |  | No | The widget description |
|  | hasSettings | boolean |  | No | Set to true if this widget has settings. This will make the cog (gear) icon display on the widget |
|  | defaultsize | array | height, width | Yes | The default size of the widget when placed in the dashboard |
|  | minsize | array | height, width | No | The minimum size a widget can be when resized on the dashboard |
|  | maxsize | array | height, width | No | The max size a widget can be when resized on the dashboard |
|  | noresize | boolean |  | No | If set to true the widget will not be allowed to be resized |
|  | icon | string |  | No | If set the widget in the dashboard will use this icon instead of the main icon |
|  | dynamic | boolean |  | No | If set to true this widget can be added multiple times |
|  | noload | boolean |  | No | If set to true then this widget will not load html through ajax |

### getSimpleWidgetDisplay

Get the Side Bar Widget Display.

**Generates:**

**Code:**

wide1800 \_("Follow Me"),
        'html' => $this->load\_view(\_\_DIR\_\_.'/views/widget.php',$displayvars)
    );
}]]>

**Array:**

| **Key** | **Type** | **Required** | **Notes** |
| --- | --- | --- | --- |
| title | string | Yes | Not Used at this time but still required (will be soon) |
| html | string | Yes | The widget HTML |

### getWidgetDisplay

This returns the HTML that will be displayed within the widget. The cog (Gear) will only display if getWidgetList stated there were settings available through "hasSettings"

**Generates:**

**Code:**

wide1800 \_("Follow Me"),
        'html' => $this->load\_view(\_\_DIR\_\_.'/views/widget.php',$displayvars)
    );
}]]>

**Array:**

| **Key** | **Type** | **Required** | **Notes** |
| --- | --- | --- | --- |
| title | string | Yes | Not Used at this time but still required (will be soon) |
| html | string | Yes | The widget HTML |

### getWidgetSettingsDisplay

This returns the HTML to be displayed when the user hits the cog (gear) icon on the widget title bar.

**Generates:**

**Code:**

wide1800 \_("Follow Me"),
        'html' => $this->load\_view(\_\_DIR\_\_.'/views/widget.php',$displayvars)
    );
}]]>

**Array:**

| **Key** | **Type** | **Required** | **Notes** |
| --- | --- | --- | --- |
| title | string | Yes | Not Used at this time but still required (will be soon) |
| html | string | Yes | The widget HTML |

### getSimpleWidgetSettingsDisplay

This returns the HTML to be displayed when the user hits the cog (gear) icon in the side bar.

**Generates:**

**Code:**

wide1800 \_("Follow Me"),
        'html' => $this->load\_view(\_\_DIR\_\_.'/views/widget.php',$displayvars)
    );
}]]>

**Array:**

| **Key** | **Type** | **Required** | **Notes** |
| --- | --- | --- | --- |
| title | string | Yes | Not Used at this time but still required (will be soon) |
| html | string | Yes | The widget HTML |

### getUserSettingsDisplay

Get user settings display. When the modal has finished loading [Developing for UCP 14+#post-body.simplewidgetsettings](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#post-body.simplewidgetsettings) is triggered with a widget\_id of 'settings' and a widget\_type\_id of null

The return array is nested so that you can have multiple views from one module

**Generates:**

**Code:**

wide1800 "zulu",
            "name" => \_("Zulu"),
            "html" => $this->load\_view(\_\_DIR\_\_.'/views/zulu.php',$vars)
        )
    );
}]]>

**Array:**

| **Key** | **Type** | **Required** | **Notes** |
| --- | --- | --- | --- |
| rawname | string | Yes | module rawname |
| name | string | Yes | The Tab's Title |
| html | string | Yes | HTML for the tab |

### poll (PHP)

Used to send and get information to/from the UCP interface. On a 5 second interval. This would be the PHP side. Make sure to utilize the javascript side as well

wide1800 "goes here");
}]]>

### getChatHistory

Returns an array of chat history to load when a new chat window is created in UCP

wide1800 'msgid',
        'from' => 'from',
        'message' => $body,
        'date' => '1517696178',
        'direction' => 'in'
    );
    reutrn array('messages' => $final, 'lastMessage' => $final['messages'][0]);
}]]>

## Javascript Module Methods

All of these methods should be in your module's javascript class definition, class definitions should be <modulerawname>C. Thus "findmefollow" turns into "FindmefollowC":

wide1800

All of these methods will only execute for the widget's parent module.

| **Method** | **Description** |
| --- | --- |
| [Developing for UCP 14+#addSimpleWidget](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#addSimpleWidget) | Triggered when a module has been added to the sidebar |
| [Developing for UCP 14+#displayWidget](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#displayWidget) | Triggered when a module's widget is displayed |
| [Developing for UCP 14+#displaySimpleWidget](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#displaySimpleWidget) | Triggered when a module's simple display finishes |
| [Developing for UCP 14+#displayWidgetSettings](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#displayWidgetSettings) | Triggered when a module's widget settings are displayed |
| [Developing for UCP 14+#displaySimpleWidgetSettings](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#displaySimpleWidgetSettings) | Triggered when a module's simple widget settings are displayed |
| [Developing for UCP 14+#showDashboard](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#showDashboard) | Triggered when a dashboard has finished loading |
| [Developing for UCP 14+#resize](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#resize) | Triggered when a module's widget is resized |
| [Developing for UCP 14+#windowState](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#windowState) | Triggered when the browser window is hidden (Values: hidden, visible) |
| [Developing for UCP 14+#prepoll](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#prepoll) | Used to generate data to send to the PHP poll function for this module |
| [poll](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#poll-(Javascript)) | Used to process data sent from the PHP poll function for this module |

### addSimpleWidget

This method is executed when the side bar widget has been added to the side bar.

wide1800

The widget id is UUID string. You can find your widget by running:

wide1800

### displayWidget

This method is executed when the side bar widget has finished loading.

wide1800

The widget id is UUID string. You can find your widget by running:

wide1800

### displaySimpleWidget

This method is executed ***after*** the side bar widget has been clicked and the window has fully extended has finished loading.

wide1800

The widget ID is a UUID string. You can find your side bar widget by running:

wide1800

### displayWidgetSettings

This method is executed when the settings window has finished loading.

wide1800

The widget ID is a UUID string. You can find the widget settings by running:

wide1800

### displaySimpleWidgetSettings

This method is executed when the settings window has finished loading.

wide1800

The widget ID is a UUID string. You can find the widget settings by running:

wide1800

### showDashboard

This method is executed when the dashboard has finished loading

wide1800

### resize

The method is executed when the widget has been resized

wide1800

The widget id is a UUID string. You can find your widget by running:

wide1800

### windowState

The method is executed when the tab in the browser (Or the browser itself) is brought into focus or out of focus

wide1800

### prepoll

This method is used to populate data to send to the PHP poll function for this module

wide1800

### poll (Javascript)

This method is used to process data returned from the PHP poll function for this module

wide1800

## UCP Javascript Events

| **Event** | **Description** |
| --- | --- |
| [Developing for UCP 14+#post-body.simplewidget](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#post-body.simplewidget) | Triggered when the simple widget display finishes loading |
| [Developing for UCP 14+#post-body.widgets](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#post-body.widgets) | Triggered when all widgets on the active dashboard finish loading |
| [Developing for UCP 14+#post-body.widget-added](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#post-body.widget-added) | Triggered when a single widget is added |
| [Developing for UCP 14+#post-body.widget-removed](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#post-body.widget-removed) | Triggered when a single widget is removed |
| [Developing for UCP 14+#post-body.widgetsettings](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#post-body.widgetsettings) | Triggered when the module settings window finishes loading |
| [Developing for UCP 14+#post-body.simplewidgetsettings](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#post-body.simplewidgetsettings) | Triggered when the simple settings window finishes loading |
| [Developing for UCP 14+#logIn](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#logIn) | Triggered when the user is "logged in" (after a login or a refresh if already logged in) |
| [Developing for UCP 14+#logOut](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#logOut) | Triggered when the user clicks log out |
| [Developing for UCP 14+#chatWindowAdded](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#chatWindowAdded) | Triggered when a chat window has been added to the screen |
| [Developing for UCP 14+#chatWindowRemoved](https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10093196/FreePBX+Open+Source+-+Developing+for+UCP+14#chatWindowRemoved) | Triggered when a chat window has been removed from the screen |

### post-body.simplewidget

This trigger is executed ***after*** the side bar widget has been clicked and the window has fully extended has finished loading.

wide1800

The widget ID is a UUID string. You can find your side bar widget by running:

wide1800

### post-body.widgets

This trigger is executed ***after*** all widgets have finished loading on a dashboard.

wide1800

### post-body.widget-added

This trigger is executed ***after*** the widget has finished loading **after** being added on a dashboard.

wide1800

The widget id is a UUID string. You can find your widget by running:

wide1800

### post-body.widget-removed

This trigger is executed ***after*** a widget has been removed from a dashboard

wide1800

The widget is the jquery object of the element before it was deleted

### post-body.widgetsettings

This trigger is executed ***after*** the html has finished loading inside a settings modal

wide1800

The widget id is a UUID string. You can find your widget by running:

wide1800

### post-body.simplewidgetsettings

This trigger is executed ***after*** the html has finished loading inside a settings modal

wide1800

The widget id is a UUID string. You can find your widget by running:

wide1800

### logIn

This trigger is executed when the user logs in

wide1800

### logOut

This trigger is executed when the user logs out

wide1800

### chatWindowAdded

This is triggered when a new chat window has been added to the page

wide1800

### chatWindowRemoved

This is triggered when a chat window has been removed from the page

wide1800

## Getting logged in User Information

To get logged in user information anywhere in your PHP script just run $this->user. All of the logged in user's information will be in this property as an array:

wide1800user]]>

## Available Libraries

### Javascript

- Async 2.1.4: <http://caolan.github.io/async/>
- Bootstrap 3.3.7: <http://getbootstrap.com/>
- Bootstrap Multi Select 0.9.13: <http://davidstutz.github.io/bootstrap-multiselect/> (See Also: [Developing for UCP 14+#Bootstrap Multiselect](https://wiki-legacy.freepbx.org/pages/viewpage.action?pageId=78479865#DevelopingforUCP14+-BootstrapMultiselect))
- Bootstrap Select 1.12.1: <https://silviomoreto.github.io/bootstrap-select/>  (See Also: [Developing for UCP 14+#Bootstrap Select](https://wiki-legacy.freepbx.org/pages/viewpage.action?pageId=78479865#DevelopingforUCP14+-BootstrapSelect)
- Bootstrap Table 1.11.0: <http://bootstrap-table.wenzhixin.net.cn/>  (See Also: [Developing for UCP 14+#Bootstrap Tables](https://wiki-legacy.freepbx.org/pages/viewpage.action?pageId=78479865#DevelopingforUCP14+-BootstrapTables))
- Bootstrap Toggle 2.2.2: <http://www.bootstraptoggle.com/>
- Emojione 2.2.7: <http://emojione.com/>
- JED: <https://github.com/messageformat/Jed>

  - The way we use this is for translations. So any string would be \_(“String”). You can also use sprint(\_(“String %s”),”word”)
- jQuery 3.1.1: <https://jquery.com/>
- jQuery UI 1.12.1: <https://jqueryui.com/>
- jQuery Migrate: 3.0.0:
- jPlayer 2.9.2: <http://jplayer.org/>
- js.cookie 2.1.3: <https://github.com/js-cookie/js-cookie>
- modernizr 3.3.1: <https://modernizr.com/>
- moment 2.20.2: <https://momentjs.com/>
- moment-duration 2.21.1: <https://github.com/jsmreese/moment-duration-format>
- notify 2.0.3: <https://alexgibson.github.io/notify.js/>
- <http://socket.io> 1.7.2: <https://socket.io/>
- Sortable 1.4.2: <http://rubaxa.github.io/Sortable/>
- node-uuid: <https://github.com/kelektiv/node-uuid>

### PHP

- mobile\_detect 2.8: <https://github.com/serbanghita/Mobile-Detect>
- symfony 3.0: <https://symfony.com/>
- uuid 3.4: <https://github.com/ramsey/uuid>
- moment 1.20: <https://github.com/fightbulc/moment.php>
- carbon 1.22.1: <https://github.com/briannesbitt/Carbon>

## Styling/Library Options

### Bootstrap Tables

All available options can also be set through HTML5 data tags: <http://bootstrap-table.wenzhixin.net.cn/documentation/>

wide1800]]>

### Bootstrap Toggle

For checkboxes we recommend styling them using bootstrap toggle which is included

All available options can also be set through HTML5 data tags: <http://www.bootstraptoggle.com/>

wide1800" data-off="">]]>

### Bootstrap Select

We recommend using this method over multiselect because the dropdown will not get stuck inside of modal boxes or containers as the dropdown is attached to the entire document body.

All available options can also be set through HTML5 data tags: <https://silviomoreto.github.io/bootstrap-select/options/>

wide1800]]>

### Bootstrap Multiselect

This is not a recommended way to show dropdowns in UCP but it is supported for legacy reasons. Options can not be set through HTML5 data tags and the drop down can get stuck in containers (see image below)

wide1800]]>

## UCP Javascript Dialogs

### Alerts

Alert styling uses <http://getbootstrap.com/components/#alerts> for colors. Using the global UCP.showAlert function is preferred over the standard javascript alert().

The ID for the global Alert Box is "alert\_modal". You can use this in conjunction with bootstrap modal events or methods: <http://getbootstrap.com/javascript/#modals>

The callback function is executed when the window is displayed.

Function:

wide1800

Example:

wide1800

### Confirms

Confirm styling uses <http://getbootstrap.com/components/#alerts> for colors. Using the global UCP.showConfirm function is preferred over the standard javascript confirm().

The ID for the global Alert Box is "confirm\_modal". You can use this in conjunction with bootstrap modal events or methods: <http://getbootstrap.com/javascript/#modals>

The callback function is only executed if the user hits accept

Function:

wide1800

Example:

wide1800

### Dialogs

The ID for the global Dialog Box is "globalModal". You can use this in conjunction with bootstrap modal events or methods: <http://getbootstrap.com/javascript/#modals>

Function:

wide1800

Example:

wide1800My Button",function() {
    console.log("Modal box is shown!");
});]]>

## UCP Javascript Date Methods

Additionally there are some new methods provided by UCP for date conversions from PHP timestamps to the user's date formats that have been set either in UCP or in the Administration panel. These methods should be used whenever parsing and displaying time/date based data is need

### UCP.humanDiff

wide1800UCP.humanDiff(1483573115)
"9 minutes ago"]]>

### UCP.dateTimeFormatter

wide1800UCP.dateTimeFormatter(1483573115)
"Wed, Jan 4, 2017 3:38 PM"]]>

### UCP.timeFormatter

wide1800UCP.timeFormatter(1483573115)
"3:38 PM"]]>

### UCP.dateFormatter

wide1800UCP.dateFormatter(1483573115)
"1/4/2017"]]>

### UCP.durationFormatter

wide1800

## UCP Javascript Date/Time Specific Variables

wide1800timezone
"America/Los\_Angeles"
>language
"en\_US"
>dateformat
"l"
>timeformat
"LT"
>datetimeformat
"llll"]]>

## UCP Javascript Utility Functions

### UCP.parseUrl

wide1800

### UCP.callModuleByMethod

wide1800

### UCP.callModulesByMethod

wide1800

### UCP.validMethod

wide1800

## UCP Javascript Chat Functions Methods

### UCP.addChat

Brings up a chat window, calling this method multiple times will add additional chat messages to the window utilizing the function UCP.addChatMessage

Function:

wide1800

Example:

wide1800bolded!', function() {
    console.log("Chat Window has loaded!")
}, true, 'out')]]>

### UCP.addChatMessage

Adds a single message to an already existing chat window. The window must already exist utilizing UCP.addChat

wide1800

Example:

wide1800bolded!', true, true, 'in')]]>

### UCP.removeChat

Remove the chat window from display

wide1800

## UCP PHP Chat functions

## Code Snippets
