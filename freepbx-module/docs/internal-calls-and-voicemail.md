# Recording internal calls and voicemail

1. Check `Inbound Internal Calls` and `Outbound Internal Calls` in the advanced settings for FreePBX extensions. Internal and external calls have separate recording policies. Apply the settings, call one extension from another, and verify that a recording appears in the monitor directory.
2. If SedaSanj shows a call as unanswered or busy, compare all CDR rows with the same `linkedid`. An `ANSWERED` status or a positive `billsec` on a related row indicates a channel-level answer. Check the call route and bridge events to distinguish an agent answer from an automated voice system answer.
3. If an internal recording exists and `SS-UPL-1004` was logged, check the call ID and both parties' numbers in the CDR and metadata file. During internal recording recovery, the module derives the start time from the call ID and calculates the end time using the WAV duration. It keeps recordings with incomplete metadata. Once the metadata is complete, use the module's recovery procedure.
4. For voicemail, check that collection is enabled in the module, the correct folder is selected, and both the audio and metadata files are readable. Explicitly enable backfill to upload older messages still in the mailbox.
5. In the lab, record an answered internal call, a genuinely busy call, an unanswered call, an inbound call, and an outbound call. Leave a voicemail too. Check the status, row count, and playback of each file in SedaSanj.

[FreePBX recording guide](https://sangomakb.atlassian.net/wiki/spaces/PG/pages/39093010/Call%2BRecording%2Bwalk%2Bthrough) · [Asterisk CDR specification](https://docs.asterisk.org/Configuration/Reporting/Call-Detail-Records-CDR/CDR-Specification/)
