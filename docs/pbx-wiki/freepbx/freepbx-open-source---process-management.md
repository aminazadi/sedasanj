---
title: FreePBX Open Source - Process Management
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10584603/FreePBX+Open+Source+-+Process+Management
system: freepbx
component: FreePBX Open Source - FreePBX 13 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

16falsedefaultlisttrue

Process Management in FreePBX is handled by a central module. This module takes care of managing long running/background processes such as:

- Zulu
- UCP Node
- XMPP (Let's Chat)
- Rest Apps
- Queue Callback (VQPlus)

There are several core methods when using the Process Management module. Keep in mind that the Process Management module uses the nodejs library called PM2 <https://github.com/Unitech/pm2>

This does not mean your app has to be written in Node. In fact PM2 supports various formats for starting background processes.

There a five main methods to using PM2 in your application

## Start

This method starts your application in the background. Your name must be unique! We suggest using your module's rawname or your module's rawname with a suffix

wide1800wide1800start("modulerawname-suffix","path to script");]]>

Your application will be started in the directory where your script lives

## Stop

To stop an application you need to simply provide the application name you declared in the start method.

Stopping an application does not remove it from the application list. Instead it puts the application in a "stopped" (non running) state. To remove an application from the list of applications you will need to use the delete method.

wide1800wide1800stop("modulerawname");]]>

## Delete

This will stop AND delete an application from the list of applications (retrieved from listProcesses).

This method should be used when uninstalling your module

wide1800wide1800delete("modulerawname");]]>

## Restart

This method will restart your application which will also increase the restart counter. This can only be used if the script was first started with the start method

wide1800wide1800restart("modulerawname");]]>

## getStatus

This will get the status of the application by name. If the application is unknown it will return false

wide1800wide1800getStatus("ucpnode");
print\_r($out);
Array
(
    [pid] => 10048
    [name] => ucpnode
    [pm2\_env] => Array
        (
            [exec\_mode] => fork\_mode
            [log\_date\_format] => YYYY-MM-DD HH:mm Z
            [watch] =>
/            [treekill] => 1
            [autorestart] => 1
            [automation] => 1
            [pmx] => 1
            [vizion] => 1
            [merge\_logs] => 1
            [name] => ucpnode
            [node\_args] => Array
                (
                )
            [pm\_exec\_path] => /usr/src/freepbx/ucpnode/node/index.js
            [env] => Array
                (
                    [PM2\_USAGE] => CLI
                    [\_] => /usr/src/freepbx/pm2/node/node\_modules/pm2/bin/pm2
                    [G\_BROKEN\_FILENAMES] => 1
                    [LESSOPEN] => ||/usr/bin/lesspipe.sh %s
                    [CVS\_RSH] => ssh
                    [QTLIB] => /usr/lib64/qt-3.3/lib
                    [LOGNAME] => asterisk
                    [HOME] => /home/asterisk
                    [SHLVL] => 1
                    [HISTCONTROL] => ignoredups
                    [NODE\_PATH] => /home/asterisk/.node/lib/node\_modules:
                    [LANG] => en\_US.UTF-8
                    [PWD] => /usr/src/freepbx/ucpnode/node
                    [PATH] => /home/asterisk/.node/bin:/usr/lib64/qt-3.3/bin:/usr/local/bin:/bin:/usr/bin:/usr/local/sbin:/usr/sbin:/sbin
                    [MAIL] => /var/spool/mail/asterisk
                    [PM2\_HOME] => /home/asterisk/.pm2
                    [ASTLOGDIR] => /var/log/asterisk
                    [USER] => asterisk
                    [QTINC] => /usr/lib64/qt-3.3/include
                    [QTDIR] => /usr/lib64/qt-3.3
                    [HISTSIZE] => 1000
                    [TERM] => xterm-256color
                    [SHELL] => /bin/bash
                    [HOSTNAME] => localhost
                    [MANPATH] => /home/asterisk/.node/share/man:
                    [ucpnode] => Array
                        (
                        )
                )
            [pm\_cwd] => /usr/src/freepbx/ucpnode/node
            [exec\_interpreter] => node
            [instances] => 1
            [pm\_out\_log\_path] => /var/log/asterisk/ucpnode\_out.log
            [pm\_err\_log\_path] => /var/log/asterisk/ucpnode\_err.log
            [pm\_pid\_path] => /home/asterisk/.pm2/pids/ucpnode-3.pid
            [km\_link] =>
            [NODE\_APP\_INSTANCE] => 0
            [vizion\_running] =>
            [PM2\_USAGE] => CLI
            [\_] => /usr/src/freepbx/pm2/node/node\_modules/pm2/bin/pm2
            [G\_BROKEN\_FILENAMES] => 1
            [LESSOPEN] => ||/usr/bin/lesspipe.sh %s
            [CVS\_RSH] => ssh
            [QTLIB] => /usr/lib64/qt-3.3/lib
            [LOGNAME] => asterisk
            [HOME] => /home/asterisk
            [SHLVL] => 1
            [HISTCONTROL] => ignoredups
            [NODE\_PATH] => /home/asterisk/.node/lib/node\_modules:
            [LANG] => en\_US.UTF-8
            [PWD] => /usr/src/freepbx/ucpnode/node
            [PATH] => /home/asterisk/.node/bin:/usr/lib64/qt-3.3/bin:/usr/local/bin:/bin:/usr/bin:/usr/local/sbin:/usr/sbin:/sbin
            [MAIL] => /var/spool/mail/asterisk
            [PM2\_HOME] => /home/asterisk/.pm2
            [ASTLOGDIR] => /var/log/asterisk
            [USER] => asterisk
            [QTINC] => /usr/lib64/qt-3.3/include
            [QTDIR] => /usr/lib64/qt-3.3
            [HISTSIZE] => 1000
            [TERM] => xterm-256color
            [SHELL] => /bin/bash
            [HOSTNAME] => localhost
            [MANPATH] => /home/asterisk/.node/share/man:
            [status] => online
            [pm\_uptime] => 1491954852420
            [axm\_actions] => Array
                (
                )
            [axm\_monitor] => Array
                (
                    [Loop delay] => Array
                        (
                            [alert] => Array
                                (
                                )
                            [agg\_type] => avg
                            [value] => 0.66ms
                        )
                )
            [axm\_options] => Array
                (
                    [default\_actions] => 1
                    [transactions] =>
                    [http] =>
                    [http\_latency] => 200
                    [http\_code] => 500
                    [ignore\_routes] => Array
                        (
                        )
                    [profiling] => 1
                    [errors] => 1
                    [alert\_enabled] => 1
                    [custom\_probes] => 1
                    [network] =>
                    [ports] =>
                    [ignoreFilter] => Array
                        (
                            [method] => Array
                                (
                                    [0] => OPTIONS
                                )
                            [url] => Array
                                (
                                )
                        )
                    [excludedHooks] => Array
                        (
                        )
                    [module\_conf] => Array
                        (
                        )
                    [module\_name] => ucpnode
                    [module\_version] => 2.4.4
                    [pmx\_version] => 1.1.0
                    [error] => 1
                )
            [axm\_dynamic] => Array
                (
                )
            [created\_at] => 1491954852420
            [pm\_id] => 3
            [restart\_time] => 0
            [unstable\_restarts] => 0
            [versioning] =>
            [node\_version] => 0.12.18
            [created\_at\_human\_diff] => 6 hours, 20 minutes
        )
    [pm\_id] => 3
    [monit] => Array
        (
            [memory] => 77012992
            [cpu] => 0
            [human\_memory] => 73.45MB
        )
)]]>

## listProcesses

List Processes is similar to getStatus except it will return a list of all processes/applications currently under the control of PM2

wide1800wide1800listProcesses();]]>
