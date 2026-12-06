---
title: FreePBX Open Source - Translating FreePBX Manually
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10355316/FreePBX+Open+Source+-+Translating+FreePBX+Manually
system: freepbx
component: FreePBX Open Source - Translating FreePBX
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

FreePBX began including the [gettext](http://www.gnu.org/software/gettext/) package for i18n since version 2.5. This makes translating (localization) to your desired language relatively simple using the following steps:

# Translation files

In each modules/<modulename>/i18n directory there is a <modulename>.pot file. This is a template file with all the strings needed for translation. Create a new language directory structure in the i18n directory and copy the <modulename>.pot file to *lang\_code*/LC\_MESSAGES/<modulename>.po Replace *lang\_code* with the proper language code for your translation (hint: see /usr/share/locale/locale.alias).

**Note:** core does not contain an i18n directory as all text for core is located in admin/i18n/*lang\_code*/LC\_MESSAGES/amp.po - [amp.mo](http://amp.mo) and the template file are in admin/i18n.

### Example

You want to translate the backup module to Danish, First check the language code for Danish in locale.alias. For Danish it is da\_DK, then create the directory structure (backup/i18n/da\_DK/LC\_MESSAGES), then copy the i18n/backup.pot to da\_DK/LC\_MESSAGES/backup.po.

## Translating the File

Continuing from our above example, in backup.po you will see several "msgid" and "msgstr" name/value pairs. "msgid" contains the string to be translated and "msgstr" will be where you put your translation for the given "msgid". Here's an example from the core module where we translate "Delete Route %s" to Spanish:

wide1800

If you are working in Linux there is a PO-editor called KBabel which you may prefer to use. Otherwise, you may also want to check out the cross-platform (Linux/Mac/Windows) editor called [Poedit](http://www.poedit.net/).

## Compiling your translation file

The .po file needs to be compiled into an .mo file before it can be used. To do this, run:

**Note:** If you are using KBabel or Poedit, the files are compiled with these programs and you don't have to do the next part

wide1800.po -o .mo]]>

For example, you have translated the backup.po, to compile it, run:

wide1800

You might have some errors to correct, which are usually a result of quoting problems or that you have not updated the header in the .po file. If you have no error and all is good, continue to the next step.

## Testing your Translation

To see your translations at work, you need to update FreePBX's code to include your translation. The file that you'll need to edit is located at /var/www/html/admin/views/menu.php (on a default CentOS install), and you'll want to look for the code block shown below:

**/var/www/html/admin/views/menu.php**

wide1800' . \_('Language') . '';
        $out .= '

';
        $out .= '- ['. \_('English') . '](#)
';
        $out .= '- [' . \_('Bulgarian') . '](#)
';
        $out .= '- [' . \_('Chinese') . '](#)
';
        $out .= '- [' . \_('German') . '](#)
';
        $out .= '- [' . \_('French') . '](#)
';
        $out .= '- [' . \_('Hebrew') . '](#)
';
        $out .= '- [' . \_('Hungarian') . '](#)
';
        $out .= '- [' . \_('Italian') . '](#)
';
        $out .= '- [' . \_('Portuguese') . '](#)
';
        $out .= '- [' . \_('Portuguese (Brasil)') . '](#)
';
        $out .= '- [' . \_('Russian') . '](#)
';
        $out .= '- [' . \_('Swedish') . '](#)
';
        $out .= '- [' . \_('Spanish') . '](#)
';
        $out .= '
';
}]]>

Once you've located the code block, you'll want to add you code to above the line that shows:

wide1800';]]>

For example, if you want to add Danish as the new language, you would add the following live above the code block above:

wide1800[' . \_('Danish') . '](#)';]]>

Finally you can test your translations by refreshing your browser window and selecting your new language. If everything looks good, zip up your translated <modules>.po and <modules.>mo files and submit them by creating a New Ticket in our bug tracker. For information on how to do that, please see FreePBX Ticket Reporting.

## Determining Translation Status

The **languagestatus** module provides developers insight into the translation status of core modules. To install the module, follow the steps below:

- Click Admin
- Choose Module Admin
- Make sure Unsupported is checked
- Check for Updates
- Install languagestatus

The module provides a menu option under Admin called **Language Status.**If you click on this, you will be greeted with a page that tells you to choose a language. If you do not have the language selection dropdown in the menu, complete the following:

- Click Settings
- Choose Advanced Settings
- Set **Show Language setting** to True

Choose a language other than English to see how well core modules are translated.
