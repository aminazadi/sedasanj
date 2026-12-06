---
title: FreePBX Open Source - PHP Code Profiling
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10519289/FreePBX+Open+Source+-+PHP+Code+Profiling
system: freepbx
component: FreePBX Open Source - Developer Corner Home
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

Profiling FreePBX is the process of finding where slowdowns in the code are. This walkthrough will guide you into installing a profiler for PHP locally on your system

## CentOS 7.x

### Install and setup PHP components

wide1800 /etc/php.d/xhprof.ini
pecl uninstall mongodb
pecl install mongodb-1.4.4
echo "extension=mongodb.so" > /etc/php.d/mongodb.ini
service httpd restart]]>

### Now Install the GUI into a web directory

wide1800

### Edit /var/www/html/xhgui-0.9.0/config/config.php, make sure this function returns true

wide1800 function() {
        return true;
    }
);]]>

### Adding the following snippet of code to xhgui/external/header.php right before ignore\_user\_abort(true); call

wide1800 $value) {
      $profile[strtr($key, ['.' => '\_'])] = $value;
  }
  $data['profile'] = $profile;
} else {
  return;
}]]>

### Add line to top of /etc/freepbx.conf

wide1800

### Browse to <webhost>/xhgui-0.9.0/webroot

## CentOS 6.x

### Install and setup PHP components

wide1800 /etc/php.d/xhprof.ini
pecl install mongo-1.4.4
echo "extension=mongo.so" > /etc/php.d/mongo.ini
service httpd restart]]>

### Now Install the GUI into a web directory

wide1800

### Edit /var/www/html/xhgui-0.5.2/config/config.php, make sure this function returns true

wide1800 function() {
        return true;
    }
);]]>

### To use in CLI commands simply do this:

wide1800]]>

### At this point you will be able to view the profiling stats in the gui. Note: this address structure is VERY INSECURE.

wide1800/xhgui/xhgui-0.5.2/webroot]]>

### For web commands applications you need include:

wide1800

### For help setting up mongodb 2.6 on CentOS 6 see the following:

<https://www.programering.com/a/MjNxYjMwATU.html>
