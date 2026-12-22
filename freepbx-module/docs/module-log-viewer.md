# Viewing Asterisk and SedaSanj logs in FreePBX

Select a source from the list on the module's Logs tab. Asterisk reads the `full` file for tracing calls and recordings. Separate sources are available for `messages`, `security`, and `queue_log`. The SedaSanj uploader log shows file preparation, queuing, and upload events.

To trace a call, find its `uniqueid` or channel name in the CDR report. Check `full` first, then the uploader log. Select `All` to see recording events. Set the line count from `10` to `2000`. The oldest line in the selected view appears first to preserve the order of multiline Asterisk messages.

`Copy all log lines` copies every loaded line, including lines outside the visible area. The module reads up to `2 MiB` from the end of the active file and masks recognized sensitive data in both displayed and copied text.

## Log file unavailable (`SS-SYS-1008`)

1. Check the file path below the log pane. Run `asterisk -rx 'logger show channels'` over SSH to see active Asterisk logging channels. Check the queue log separately in the Asterisk settings.
2. If the required output is enabled, verify that the FreePBX web user can read the file. Do not make it world-readable.
3. Select the source again and click `Refresh`. Make a test call and check its events in both sources.

Each PBX's Asterisk settings determine message levels and destinations. Enable the required level while troubleshooting and restore the normal level after testing. [Official Asterisk logging configuration guide](https://docs.asterisk.org/Configuration/Core-Configuration/Logging-Configuration/)
