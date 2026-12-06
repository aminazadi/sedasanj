---
title: 'res_http_media_cache: HTTP media cache¶'
source: https://docs.asterisk.org/Certified-Asterisk_20.7_Documentation/API_Documentation/Module_Configuration/res_http_media_cache/
system: asterisk
component: Certified-Asterisk_20.7_Documentation
version: all
kind: reference
tags: []
last_verified: '2026-12-06'
---

# res\_http\_media\_cache: HTTP media cache

This configuration documentation is for functionality provided by res\_http\_media\_cache.

## Configuration File: http\_media\_cache.conf

### [general]: General configuration

#### Configuration Option Reference

| Option Name | Type | Default Value | Regular Expression | Description | Since |
| --- | --- | --- | --- | --- | --- |
| dns\_cache\_timeout\_secs | Integer | 60 | false | The life-time for DNS cache entries. See https://curl.se/libcurl/c/CURLOPT\_DNS\_CACHE\_TIMEOUT.html for details. |  |
| follow\_location | Boolean | yes | false | Follow HTTP 3xx redirects on requests. See https://curl.se/libcurl/c/CURLOPT\_FOLLOWLOCATION.html for details. |  |
| max\_redirects | Integer | 8 | false | The maximum number of redirects to follow. See https://curl.se/libcurl/c/CURLOPT\_MAXREDIRS.html for details. |  |
| protocols | String |  | false | The comma separated list of allowed protocols for the request. Available with cURL 7.85.0 or later. See https://curl.se/libcurl/c/CURLOPT\_PROTOCOLS\_STR.html for details. |  |
| proxy | String |  | false | The proxy to use for requests. See https://curl.se/libcurl/c/CURLOPT\_PROXY.html for details. |  |
| redirect\_protocols | String |  | false | The comma separated list of allowed protocols for redirects. Available with cURL 7.85.0 or later. See https://curl.se/libcurl/c/CURLOPT\_REDIR\_PROTOCOLS\_STR.html for details. |  |
| timeout\_secs | Integer | 180 | false | The maximum time the transfer is allowed to complete in seconds. See https://curl.se/libcurl/c/CURLOPT\_TIMEOUT.html for details. |  |
| user\_agent | String | asterisk-libcurl-agent/1.0 | false | The HTTP User-Agent to use for requests. See https://curl.se/libcurl/c/CURLOPT\_USERAGENT.html for details. |  |

### Generated Version

This documentation was generated from Asterisk branch certified/20.7 using version GIT
