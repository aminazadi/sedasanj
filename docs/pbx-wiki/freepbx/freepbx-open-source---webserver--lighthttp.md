---
title: 'FreePBX Open Source - Webserver: LIGHTHTTP'
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/12058770/FreePBX+Open+Source+-+Webserver+LIGHTHTTP
system: freepbx
component: FreePBX Open Source - Unsupported Alternative Tools
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

|  |  |
| --- | --- |
| **Project Name** | LIGHTHTTPD |
| **Documentation URL** | <http://redmine.lighttpd.net/projects/lighttpd/wiki> |
| **Page Content By** | dziny |
| **Last Updated** | September, 08 2014 - 12:58PM MST |

These instructions are for Debian/Ubuntu but can be modified for CentOS using the following link: <http://sysadminman.net/blog/2008/configuring-lightppd-for-use-with-asterisk-freepbx-41>

## Install

**Install packages**

wide1800

**Add to /etc/rc.local to start fast cgi on boot**

wide1800

**Edit /etc/lighthttpd/lighthttpd.conf**

wide1800 ((
"host" => "127.0.0.1",
"port" => 4001
)))
 
$HTTP["remoteip"] !~ "192.168.7|154.147.281.10" { #use this if you want to limit
$HTTP["url"] =~ "^/" { #access to listed IPS, in this example
url.access-deny = ( "" ) #192.168.7.0/24 and 154.147.281.10/32
}
}
 
server.document-root = "/var/www/html/" #(or /var/www/)
server.upload-dirs = ( "/var/cache/lighttpd/uploads" )
server.errorlog = "/var/log/lighttpd/error.log"
server.pid-file = "/var/run/lighttpd/lighttpd.pid"
server.username = "asterisk"
server.groupname = "asterisk"
 
index-file.names = ( "index.php", "index.html",
"index.htm", "default.htm",
" index.lighttpd.html" )
 
url.access-deny = ( "~", ".inc" )
 
static-file.exclude-extensions = ( ".php", ".pl", ".fcgi" )
 
include\_shell "/usr/share/lighttpd/use-ipv6.pl"
 
dir-listing.encoding = "utf-8"
server.dir-listing = "enable"
 
compress.cache-dir = "/var/cache/lighttpd/compress/"
compress.filetype = ( "application/x-javascript", "text/css", "text/html", "text/plain" )
 
include\_shell "/usr/share/lighttpd/create-mime.assign.pl"
include\_shell "/usr/share/lighttpd/include-conf-enabled.pl"]]>

**Set Permissions**

wide1800

**Edit /etc/cron.daily/lighthttpd to look like**

wide1800

That should be it, after starting lighttpd should work with freebpx running with asterisk owner.
